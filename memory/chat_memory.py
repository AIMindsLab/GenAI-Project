class ChatMemory:
    def __init__(self):
        self.memory = {}


    def store_message(self, chat_id: str, message: list):
        if chat_id not in self.memory:
            self.memory[chat_id] = []
        self.memory[chat_id]=message

    def get_memory(self,chat_id: str):
        return self.memory.get(chat_id, [])