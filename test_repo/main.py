from auth import login

def start_app():
    user = login("alice", "pass123")
    print(f"Started for {user}")

if __name__ == "__main__":
    start_app()
