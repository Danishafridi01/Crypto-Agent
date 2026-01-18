import sys
from agent import CryptoAgent

def main():
    print("Initializing Crypto Agent...")
    agent = CryptoAgent()
    print("Crypto Agent Ready! (Type 'exit' to quit)")
    print("-" * 50)
    
    while True:
        try:
            user_input = input("User: ").strip()
            if user_input.lower() in ["exit", "quit"]:
                print("Goodbye!")
                break
            
            if not user_input:
                continue
                
            response = agent.process_query(user_input)
            print(f"Agent: {response}")
            print("-" * 50)
            
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    main()
