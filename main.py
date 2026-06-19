import logging
import os
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s — %(message)s",
)

from app.agent import ResumeAgent

EXIT_COMMANDS = {"exit", "quit", "bye", "q"}


def main():
    print("\nResume Agent")
    print("============")
    print("Examples:")
    print("  • Tailor my resume for https://jobs.example.com/senior-ai-engineer")
    print("  • Mark as applied")
    print("  • Type 'exit' to quit")
    print()

    agent = ResumeAgent()

    while True:
        try:
            user_message = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_message:
            continue

        if user_message.lower() in EXIT_COMMANDS:
            print("Goodbye!")
            break

        agent.run(user_message)
        print()


if __name__ == "__main__":
    main()
