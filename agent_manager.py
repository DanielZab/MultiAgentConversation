from __future__ import annotations
from dataclasses import dataclass
import threading
from gpt_service import GptService
from tts_service import TtsService
from audio_service import AudioService
import random
import logging


@dataclass
class AgentInfo:
    name: str
    system_prompt: str
    voice: str


class Agent:
    system_prompt_base = "You are one speaker in a conversation with multiple parties. Respond from only one perspective. Incoming messages may include speaker labels in square brackets (e.g. [Alice], [Bob]) to distinguish different users. Treat these labels as metadata only. Do not include square brackets, do not include speaker labels, do not include asterisks, do not include quotation marks in your responses. Your response must contain verify using the regex [a-zA-Z0-9\., ]+ and nothing else. Try not to exceed 5 sentences."

    def __init__(self, info: AgentInfo, manager: AgentManager):
        self.name = info.name
        self.manager = manager
        self.system_prompt = info.system_prompt
        self.history = [
            {
                "role": "system",
                "content": " ".join([self.system_prompt_base, self.system_prompt]),
            }
        ]
        self.terminate_flag = False
        self.active = False
        self.voice = info.voice
        self.condition_obj = threading.Condition(lock=threading.Lock())

    def add_history(self, role: str, message: str):
        self.history.append({"role": role, "content": message})

    def log(self, message):
        logging.getLogger(f"Agent.{self.name}").debug(message)

    def run(self):
        self.log(f"Thread {self.name} started")
        try:
            while True:
                self.condition_obj.acquire()
                if not self.terminate_flag:
                    self.condition_obj.wait()
                self.condition_obj.release()

                if self.terminate_flag:
                    logging.getLogger(f"Agent.{self.name}").info(
                        f"{self.name} received termination signal, quitting"
                    )
                    break

                if not self.active:
                    logging.getLogger(f"Agent.{self.name}").warning(
                        f"{self.name} has awakened although not active, continuing"
                    )
                    continue

                with self.manager.generate_lock:
                    self.log("Claimed gen lock")
                    response: str = GptService.get_response(
                        self.history,
                    )
                    self.say(response)
                    audio = self.generate_audio(response)
                    self.log("Releasing gen lock")

                with self.manager.speak_lock:
                    self.log("Claimed speak lock")
                    random.choice(self.get_other_nonuser_agents()).activate()
                    self.speak(audio)
                    self.deactivate()
                    self.log("Releasing speak lock")

        except Exception as e:
            self.terminate_flag = True
            logging.getLogger(f"Agent.{self.name}").info(
                f"{type(e).__name__} occured for {self.name}, quitting gracefully"
            )
            logging.getLogger(f"Agent.{self.name}").debug(e, exc_info=True)
            self.manager.close()

    def get_other_nonuser_agents(self):
        return [
            agent for agent in self.manager.get_nonuser_agents() if agent is not self
        ]

    def activate(self):
        self.active = True
        self.condition_obj.acquire()
        self.condition_obj.notify()
        self.condition_obj.release()

    def terminate(self):
        if not self.terminate_flag:
            self.condition_obj.acquire()
            self.terminate_flag = True
            self.condition_obj.notify_all()
            self.condition_obj.release()

    def deactivate(self):
        self.active = False

    def generate_audio(self, text) -> str:
        return TtsService.generate(self.voice, text)

    def say(self, response):
        self.manager.agent_says(self, response)

    def speak(self, audio_path):
        AudioService.speak(audio_path)


class UserAgent(Agent):
    def __init__(self, name, manager):
        super().__init__(AgentInfo(name=name, system_prompt="", voice=name), manager)

    def run(self):
        return


class AgentManager:
    def __init__(self, agent_infos: list[AgentInfo]):
        self.agents: list[Agent] = [Agent(info, self) for info in agent_infos]
        self.generate_lock = threading.Lock()
        self.speak_lock = threading.Lock()
        self.threads: list[threading.Thread] = []

    def agent_says(self, agent: Agent, message: str):
        original_message = message
        for current_agent in self.agents:
            role = "user"
            message = original_message
            if current_agent is agent:
                role = "assistant"
            else:
                message = f"[{agent.name}] {message}"
            current_agent.add_history(role, message)

    def get_nonuser_agents(self):
        return [agent for agent in self.agents if not isinstance(agent, UserAgent)]

    def start_agents(self, start_prompt: str):
        user_agent = UserAgent("User", self)
        self.agents.append(user_agent)
        self.agent_says(user_agent, start_prompt)
        logging.getLogger(__name__).info(f"Starting {len(self.agents)} agents")
        self.threads = [threading.Thread(target=agent.run) for agent in self.agents]
        for thread in self.threads:
            thread.start()
        self.agents[0].activate()
        try:
            for thread in self.threads:
                thread.join()
        except KeyboardInterrupt:
            logging.getLogger(__name__).info(
                "KeyboardInterrupt received; shutting down agents..."
            )
            self.close()
        finally:
            logging.getLogger(__name__).info("Program exited gracefully")

    def close(self):
        _ = [agent.terminate() for agent in self.agents]
        for thread in self.threads:
            thread.join()
