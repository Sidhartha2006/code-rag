class UserService:
    def authenticate(self, username, password):
        # Fake auth for demo
        if password == "pass123":
            return username
        return None
