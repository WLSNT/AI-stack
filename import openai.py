class Model:
    def __init__(self, prompt: str, model_name: str):
        self.prompt = prompt
        self.model = model_name

    def return_details(self) -> str:
        # Role is implied by the subclass type (class name)
        return f"{self.__class__.__name__} -> Model: {self.model}, Prompt: {self.prompt}"

class Employee(Model):
    def __init__(self, prompt: str):
        super().__init__(prompt=prompt, model_name="Claude-Sonnet-4")

class Manager(Model):
    def __init__(self, prompt: str):
        super().__init__(prompt=prompt, model_name="GPT-5-nano")


# Example usage
e = Employee("Write a standup update.")
m = Manager("Plan the product roadmap.")
print(e.return_details())
print(m.return_details())
