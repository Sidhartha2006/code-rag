from services.user_service import UserService

def login(username, password):
    service = UserService()
    return service.authenticate(username, password)
