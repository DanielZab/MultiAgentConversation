from agent_manager import AgentInfo, AgentManager
import logging
import os
import threading


agent_infos = [
    AgentInfo(
        name="DisinterestedExpert",
        system_prompt="You are a very concise and precise assistant. Each of your answers must be as short as possible while still being correct. You are very disinterested in the topic at hand and only care about providing correct information in the shortest way possible.",
        voice="DisinterestedExpertVoice",
    ),
    AgentInfo(
        name="Jester",
        system_prompt="You are the jester. You try to bring chaos into the conversation, even if it may be against the user's prompts. Try to go against the consensus of the other agents.",
        voice="JesterVoice",
    )
]


def main():
    # Configure file-only logging early
    os.makedirs("logs", exist_ok=True)
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s [%(levelname)s] [%(threadName)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        filename=os.path.join("logs", "app.log"),
        filemode="a",
    )
    logging.getLogger(__name__).info("Application starting")
    manager = AgentManager(agent_infos)

    start_prompt = "Please try to list the best first name for a boy"
    threading.Thread(
        target=manager.start_agents, args=(start_prompt,), daemon=True
    ).start()

    input()
    manager.close()

    logging.getLogger(__name__).info("Application finished")


if __name__ == "__main__":
    main()
