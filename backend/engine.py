import openai
import os
import re
from typing import Callable, Optional, List
from schemas import TeamConfig
import prompts

# Ensure API key is available
if not os.environ.get("POE_API_KEY"):
    # Fallback for testing if env var not set, though it should be
    pass

client = openai.AsyncOpenAI(
  api_key=os.environ.get("POE_API_KEY"),
  base_url="https://api.poe.com/v1",
)

class Model:
    def __init__(self, prompt: str, model_name: str, config: TeamConfig, event_callback: Optional[Callable] = None):
        self.prompt = prompt
        self.model = model_name
        self.config = config
        self.event_callback = event_callback

    def return_details(self) -> str:
        return f"{self.__class__.__name__} -> Model: {self.model}, Prompt: {self.prompt}"

    def log_event(self, target: str, content: str):
        if self.event_callback:
            self.event_callback(source=self.__class__.__name__, target=target, content=content)

class PromptCreator(Model):
    BASE_SYSTEM_PROMPT = prompts.BASE_SYSTEM_PROMPT

    def __init__(self, user_request: str, config: TeamConfig, event_callback: Optional[Callable] = None):
        # Use the configured prompter model
        super().__init__(prompt=self.BASE_SYSTEM_PROMPT, model_name=config.prompter_model, config=config, event_callback=event_callback)
        self.user_request = user_request

    async def generate_prompts(self) -> tuple[str, str, str, str]:
        extra_body = {}
        # Use prompter thinking budget for prompt creation
        if self.config.prompter_thinking_budget > 0:
             extra_body["thinking_budget"] = self.config.prompter_thinking_budget

        print(f"[PromptCreator] Calling model: {self.model}")
        print(f"[PromptCreator] Extra body: {extra_body}")
        
        try:
            response = await client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.prompt},
                    {"role": "user", "content": self.user_request},
                ],
                extra_body=extra_body,
                temperature=0.4,
            )
        except openai.BadRequestError as e:
            # If the error is about the thinking_budget parameter, retry without it
            error_msg = str(e)
            if "thinking_budget" in error_msg or "Unrecognized request argument" in error_msg or "Failed to parse parameters" in error_msg:
                print(f"[PromptCreator] Model {self.model} does not support thinking_budget. Retrying without it.")
                if "thinking_budget" in extra_body:
                    del extra_body["thinking_budget"]
                
                response = await client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": self.prompt},
                        {"role": "user", "content": self.user_request},
                    ],
                    extra_body=extra_body,
                    temperature=0.4,
                )
            else:
                raise e

        content = response.choices[0].message.content
        print(f"[PromptCreator] Response length: {len(content)} chars")
        print(f"[PromptCreator] First 500 chars: {content[:500]}")
        
        manager, e1, e2, e3 = self._split_prompts(content)
        return manager.strip(), e1.strip(), e2.strip(), e3.strip()

    def _split_prompts(self, content: str) -> tuple[str, str, str, str]:
        # Regex to match markers like "Manager Prompt:", "**Manager Prompt:**", etc.
        # Matches: optional markdown (** or ##), "Manager/E1/E2/E3 Prompt", optional colon, optional markdown
        pattern = r'((?:\*\*|#+\s*)?(?:Manager|E1|E2|E3) Prompt:?(?:\*\*)?)'
        
        parts = re.split(pattern, content, flags=re.IGNORECASE)
        
        prompts = {}
        current_key = None
        
        for part in parts:
            if not part.strip():
                continue
            
            # Check if this part is a marker
            if re.match(r'(?:\*\*|#+\s*)?(?:Manager|E1|E2|E3) Prompt:?(?:\*\*)?', part, re.IGNORECASE):
                # Extract the key (Manager, E1, E2, or E3)
                key_match = re.search(r'(Manager|E1|E2|E3)', part, re.IGNORECASE)
                if key_match:
                    current_key = key_match.group(1).upper()
            elif current_key:
                # This is content for the current key
                if current_key not in prompts:
                    prompts[current_key] = ""
                prompts[current_key] += part.strip() + "\n"
        
        # Return the prompts in the expected order
        manager = prompts.get("MANAGER", "")
        e1 = prompts.get("E1", "")
        e2 = prompts.get("E2", "")
        e3 = prompts.get("E3", "")
        
        return manager, e1, e2, e3

class Manager(Model):
    def __init__(self, prompt: str, config: TeamConfig, event_callback: Optional[Callable] = None):
        super().__init__(prompt=prompt, model_name=config.manager_model, config=config, event_callback=event_callback)

class Employee(Model):
    def __init__(self, prompt: str, config: TeamConfig, event_callback: Optional[Callable] = None):
        super().__init__(prompt=prompt, model_name=config.employee_model, config=config, event_callback=event_callback)

class Group:
    def __init__(self, members: List[Model]):
        self.members = members

    def list_members(self) -> str:
        member_details = [member.return_details() for member in self.members]
        return "\n".join(member_details)

async def create_team_from_request(user_request: str, config: TeamConfig, event_callback: Optional[Callable] = None) -> Group:
    prompt_creator = PromptCreator(user_request=user_request, config=config, event_callback=event_callback)
    
    # Log that we are generating prompts
    if event_callback:
        event_callback(source="System", target="PromptCreator", content="Generating team prompts...")
    
    manager_prompt, e1_prompt, e2_prompt, e3_prompt = await prompt_creator.generate_prompts()
    
    if event_callback:
        event_callback(source="PromptCreator", target="System", content="Prompts generated successfully")
    
    manager = Manager(prompt=manager_prompt, config=config, event_callback=event_callback)
    e1 = Employee(prompt=e1_prompt, config=config, event_callback=event_callback)
    e2 = Employee(prompt=e2_prompt, config=config, event_callback=event_callback)
    e3 = Employee(prompt=e3_prompt, config=config, event_callback=event_callback)
    
    return Group(members=[manager, e1, e2, e3])

async def call_model(model_instance: Model, message: str) -> str:
    extra_body = {}
    budget = 0
    
    if isinstance(model_instance, Manager):
        budget = model_instance.config.manager_thinking_budget
    elif isinstance(model_instance, Employee):
        budget = model_instance.config.employee_thinking_budget
    
    if budget > 0:
        extra_body["thinking_budget"] = budget

    # Log the model call
    print("\n" + "="*80)
    print(f"🤖 CALLING MODEL: {model_instance.model}")
    print(f"📝 ROLE: {model_instance.__class__.__name__}")
    print("="*80)
    print(f"📥 INPUT MESSAGE:\n{message[:500]}{'...' if len(message) > 500 else ''}")
    print("-"*80)

    try:
        response = await client.chat.completions.create(
            model=model_instance.model,
            messages=[
                {"role": "system", "content": model_instance.prompt},
                {"role": "user", "content": message},
            ],
            extra_body=extra_body,
            max_tokens=8192  # Safety cap to prevent infinite loops/runaway costs
        )
        result = response.choices[0].message.content
        
        # Log the response
        print(f"📤 OUTPUT MESSAGE:\n{result[:500]}{'...' if len(result) > 500 else ''}")
        print("="*80 + "\n")
        
        return result
    except openai.BadRequestError as e:
        # If the error is about the thinking_budget parameter, retry without it
        error_msg = str(e)
        if "thinking_budget" in error_msg or "Unrecognized request argument" in error_msg or "Failed to parse parameters" in error_msg:
            print(f"⚠️  Model {model_instance.model} does not support thinking_budget. Retrying without it.")
            if "thinking_budget" in extra_body:
                del extra_body["thinking_budget"]
            
            response = await client.chat.completions.create(
                model=model_instance.model,
                messages=[
                    {"role": "system", "content": model_instance.prompt},
                    {"role": "user", "content": message},
                ],
                extra_body=extra_body,
                max_tokens=8192
            )
            result = response.choices[0].message.content
            
            # Log the response
            print(f"📤 OUTPUT MESSAGE:\n{result[:500]}{'...' if len(result) > 500 else ''}")
            print("="*80 + "\n")
            
            return result
        else:
            raise e
    
async def run_team_cycle(team: Group, user_message: str, event_callback: Optional[Callable] = None) -> str:
    manager: Manager = team.members[0]
    e1: Employee = team.members[1]
    e2: Employee = team.members[2]
    e3: Employee = team.members[3]

    # 1. Manager receives request
    if event_callback:
        event_callback(source="User", target="Manager", content=user_message)

    # 2. Manager Clarification
    print("[DEBUG] Starting Manager Clarification...")
    if event_callback:
        event_callback(source="System", target="Manager", content="Manager analyzing request and asking clarifying questions...")
    
    clarification_prompt = prompts.get_clarification_prompt(user_message)
    print(f"[DEBUG] Clarification Prompt: {clarification_prompt[:100]}...")
    manager_clarification = await call_model(manager, clarification_prompt)
    
    # Show the full clarification response
    print("\n" + "🔍"*40)
    print("MANAGER CLARIFICATION CHECK")
    print("🔍"*40)
    print(f"Full Response:\n{manager_clarification}")
    print("🔍"*40)
    
    # Check if Manager needs clarification
    # Priority: If there are questions, always return them even if "NO_CLARIFICATION_NEEDED" is present
    has_questions = "QUESTION" in manager_clarification.upper()
    has_no_clarification = "NO_CLARIFICATION_NEEDED" in manager_clarification
    
    print(f"[DEBUG] Has questions: {has_questions}")
    print(f"[DEBUG] Has NO_CLARIFICATION_NEEDED: {has_no_clarification}")
    
    if has_questions or not has_no_clarification:
        print("✋ DECISION: Clarification IS needed - returning questions to user")
        print("🔍"*40 + "\n")
        # Manager asked questions. Return them to the user and stop the cycle.
        if event_callback:
            event_callback(source="Manager", target="User", content=manager_clarification)
        return manager_clarification
    
    print("✅ DECISION: No clarification needed - proceeding with team cycle")
    print("🔍"*40 + "\n")
    
    # Proceed if no clarification needed
    if event_callback:
        event_callback(source="System", target="Manager", content="Clarification not needed. Proceeding to brief creation...")

    # 3. Manager produces a structured brief
    if event_callback:
        event_callback(source="System", target="Manager", content="Manager creating task brief for team...")

    manager_brief_prompt = prompts.get_manager_brief_prompt(user_message)
    manager_brief = await call_model(manager, manager_brief_prompt)
    
    if event_callback:
        event_callback(source="Manager", target="Team", content=f"Project Brief Created:\n{manager_brief}")

    # 2. Parse markers from manager_brief   
    # This handles multi-line content and variations in spacing
    
    # Define the markers
    markers = ["CONTEXT", "OBJECTIVE", "E1_TASK", "E2_TASK", "E3_TASK"]
    sections = {m: "" for m in markers}
    
    # Create a regex pattern to split by markers
    # Pattern looks like: (CONTEXT:|OBJECTIVE:|...)
    pattern = r'(' + '|'.join([f"{m}:" for m in markers]) + r')'
    
    # Split the text by markers
    parts = re.split(pattern, manager_brief)
    
    current_marker = None
    for part in parts:
        part = part.strip()
        if not part:
            continue
            
        # Check if this part is a marker (without the colon)
        is_marker = False
        for m in markers:
            if part == f"{m}:":
                current_marker = m
                is_marker = True
                break
        
        if is_marker:
            continue
            
        # If we have a current marker, append this content
        if current_marker:
            sections[current_marker] += part + "\n"
            
    # Extract values
    context = sections["CONTEXT"].strip()
    objective = sections["OBJECTIVE"].strip()
    e1_task = sections["E1_TASK"].strip()
    e2_task = sections["E2_TASK"].strip()
    e3_task = sections["E3_TASK"].strip()
    
    # Fallback if parsing failed (e.g. model didn't use markers correctly)
    if not e1_task: 
        # Try to find "E1" or "Research" in the text if strict parsing failed
        if event_callback:
            event_callback(source="System", target="Manager", content="Warning: Strict parsing failed, attempting fallback...")
        e1_task = "Research the user request thoroughly."
    if not e2_task: e2_task = "Analyze the findings."
    if not e3_task: e3_task = "Verify the information."
    
    # 4. Delegate to employees with full context and specific tasks
    if event_callback:
        event_callback(source="Manager", target="Team", content="Delegating tasks to employees...")

    # E1 works with full context and specific task
    e1_full_prompt = prompts.get_e1_task_prompt(context, objective, e1_task, user_message)
    
    if event_callback:
        event_callback(source="Manager", target="E1", content=f"Research Lead Task: {e1_task}")
    e1_response = await call_model(e1, e1_full_prompt)
    if event_callback:
        event_callback(source="E1", target="Manager", content=e1_response)

    # E2 receives E1's output plus their specific task
    e2_full_prompt = prompts.get_e2_task_prompt(context, objective, e2_task, user_message, e1_response)
    
    if event_callback:
        event_callback(source="Manager", target="E2", content=f"Analysis Lead Task: {e2_task}")
    e2_response = await call_model(e2, e2_full_prompt)
    if event_callback:
        event_callback(source="E2", target="Manager", content=e2_response)

    # E3 receives both outputs plus their specific task
    e3_full_prompt = prompts.get_e3_task_prompt(context, objective, e3_task, user_message, e1_response, e2_response)
    
    if event_callback:
        event_callback(source="Manager", target="E3", content=f"Fact-Check Lead Task: {e3_task}")
    e3_response = await call_model(e3, e3_full_prompt)
    if event_callback:
        event_callback(source="E3", target="Manager", content=e3_response)

    # 3. Manager reviews and decides if clarification is needed
    if event_callback:
        event_callback(source="System", target="Manager", content="Manager reviewing employee outputs...")
    
    review_prompt = prompts.get_review_prompt(user_message, e1_response, e2_response, e3_response)
    
    manager_review = await call_model(manager, review_prompt)
    if event_callback:
        event_callback(source="Manager", target="System", content=manager_review)
    
    
    # 4. Iterative clarification (if needed)
    max_iterations = manager.config.max_iterations  # Use configured max iterations
    iteration = 0
    
    while "CLARIFY:" in manager_review and iteration < max_iterations:
        iteration += 1
        if event_callback:
            event_callback(source="System", target="Manager", content=f"Starting clarification round {iteration}...")
        
        # Parse clarification requests
        lines = manager_review.split('\n')
        for line in lines:
            if line.strip().startswith("CLARIFY:"):
                # Extract employee and question
                parts = line.replace("CLARIFY:", "").strip().split("-", 1)
                if len(parts) == 2:
                    employee_name = parts[0].strip()
                    question = parts[1].strip()
                    
                    # Route to correct employee
                    if "E1" in employee_name.upper():
                        if event_callback:
                            event_callback(source="Manager", target="E1", content=question)
                        clarification = await call_model(e1, f"Previous context: {e1_response}\n\nManager's question: {question}")
                        if event_callback:
                            event_callback(source="E1", target="Manager", content=clarification)
                        e1_response += f"\n\n[Clarification]: {clarification}"
                    
                    elif "E2" in employee_name.upper():
                        if event_callback:
                            event_callback(source="Manager", target="E2", content=question)
                        clarification = await call_model(e2, f"Previous context: {e2_response}\n\nManager's question: {question}")
                        if event_callback:
                            event_callback(source="E2", target="Manager", content=clarification)
                        e2_response += f"\n\n[Clarification]: {clarification}"
                    
                    elif "E3" in employee_name.upper():
                        clarification = await call_model(e3, f"Previous context: {e3_response}\n\nManager's question: {question}")
                        if event_callback:
                            event_callback(source="E3", target="Manager", content=clarification)
                        e3_response += f"\n\n[Clarification]: {clarification}"
        
        # Manager reviews again
        review_prompt = prompts.get_review_prompt(user_message, e1_response, e2_response, e3_response)
        
        manager_review = await call_model(manager, review_prompt)
        if event_callback:
            event_callback(source="Manager", target="System", content=manager_review)

    # 5. Final synthesis
    if event_callback:
        event_callback(source="System", target="Manager", content="Manager synthesizing final response...")
    
    synthesis_prompt = prompts.get_synthesis_prompt(user_message, e1_response, e2_response, e3_response)
    
    final_response = await call_model(manager, synthesis_prompt)
    if event_callback:
        event_callback(source="Manager", target="User", content=final_response)
    
    return final_response

async def run_manager_only_cycle(team: Group, user_message: str, conversation_history: str, event_callback: Optional[Callable] = None) -> str:
    """
    Simplified cycle where only the Manager responds.
    The Manager can optionally delegate to employees if needed.
    """
    manager = team.members[0]
    e1 = team.members[1]
    e2 = team.members[2]
    e3 = team.members[3]

    # 1. Manager receives the follow-up message
    if event_callback:
        event_callback(source="User", target="Manager", content=user_message)
    
    # 2. Manager decides: handle directly or delegate?
    delegation_prompt = prompts.get_manager_decision_prompt(user_message, conversation_history)
    
    if event_callback:
        event_callback(source="System", target="Manager", content="Manager evaluating request...")
    manager_decision = await call_model(manager, delegation_prompt)
    if event_callback:
        event_callback(source="Manager", target="System", content=manager_decision)
    
    # 3. Check if Manager is delegating or handling directly
    if manager_decision.strip().startswith("DIRECT:"):
        # Manager handles it directly
        direct_response = manager_decision.replace("DIRECT:", "").strip()
        if event_callback:
            event_callback(source="Manager", target="User", content=direct_response)
        return direct_response
    
    elif "DELEGATE:" in manager_decision:
        # Manager is delegating to employees
        if event_callback:
            event_callback(source="System", target="Manager", content="Manager delegating to employees...")
        
        # Parse delegation requests
        employee_responses = {}
        accumulated_context = ""
        lines = manager_decision.split('\n')
        
        for line in lines:
            if line.strip().startswith("DELEGATE:"):
                # Extract employee and task
                parts = line.replace("DELEGATE:", "").strip().split("-", 1)
                if len(parts) == 2:
                    employee_names = parts[0].strip()
                    task = parts[1].strip()
                    
                    # Route to employees
                    current_task_prompt = f"{task}\n\n{accumulated_context}" if accumulated_context else task
                    
                    if "E1" in employee_names.upper():
                        if event_callback:
                            event_callback(source="Manager", target="E1", content=task)
                        e1_response = await call_model(e1, current_task_prompt)
                        if event_callback:
                            event_callback(source="E1", target="Manager", content=e1_response)
                        employee_responses["E1"] = e1_response
                        accumulated_context += f"\n\n=== E1 OUTPUT ===\n{e1_response}\n=================\n"
                    
                    if "E2" in employee_names.upper():
                        if event_callback:
                            event_callback(source="Manager", target="E2", content=task)
                        e2_response = await call_model(e2, current_task_prompt)
                        if event_callback:
                            event_callback(source="E2", target="Manager", content=e2_response)
                        employee_responses["E2"] = e2_response
                        accumulated_context += f"\n\n=== E2 OUTPUT ===\n{e2_response}\n=================\n"
                    
                    if "E3" in employee_names.upper():
                        if event_callback:
                            event_callback(source="Manager", target="E3", content=task)
                        e3_response = await call_model(e3, current_task_prompt)
                        if event_callback:
                            event_callback(source="E3", target="Manager", content=e3_response)
                        employee_responses["E3"] = e3_response
                        accumulated_context += f"\n\n=== E3 OUTPUT ===\n{e3_response}\n=================\n"
        
        # 4. Manager synthesizes employee responses
        if employee_responses:
            if event_callback:
                event_callback(source="System", target="Manager", content="Manager synthesizing employee responses...")
            
            synthesis_prompt = prompts.get_manager_synthesis_prompt(user_message, employee_responses)
            
            final_response = await call_model(manager, synthesis_prompt)
            if event_callback:
                event_callback(source="Manager", target="User", content=final_response)
            return final_response
        else:
            # Fallback if delegation parsing failed
            return manager_decision
    
    else:
        # Fallback: treat the whole response as direct
        if event_callback:
            event_callback(source="Manager", target="User", content=manager_decision)
        return manager_decision
