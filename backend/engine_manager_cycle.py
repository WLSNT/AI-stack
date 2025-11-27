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
    event_callback(source="User", target="Manager", content=user_message)
    
    # 2. Manager decides: handle directly or delegate?
    delegation_prompt = f"""
Previous conversation context:
{conversation_history}

New user message: {user_message}

You are the Manager. Decide if you can answer this directly or if you need employee help.

If you can handle it yourself, respond with:
DIRECT: [Your response to the user]

If you need employee help, respond with:
DELEGATE: [Employee name(s)] - [Specific task/question for them]

You can delegate to: E1 (Research), E2 (Analysis), E3 (Fact-Check)
"""
    
    event_callback(source="System", target="Manager", content="Manager evaluating request...")
    manager_decision = await call_model(manager, delegation_prompt)
    event_callback(source="Manager", target="System", content=manager_decision)
    
    # 3. Check if Manager is delegating or handling directly
    if manager_decision.strip().startswith("DIRECT:"):
        # Manager handles it directly
        direct_response = manager_decision.replace("DIRECT:", "").strip()
        event_callback(source="Manager", target="User", content=direct_response)
        return direct_response
    
    elif "DELEGATE:" in manager_decision:
        # Manager is delegating to employees
        event_callback(source="System", target="Manager", content="Manager delegating to employees...")
        
        # Parse delegation requests
        employee_responses = {}
        lines = manager_decision.split('\n')
        
        for line in lines:
            if line.strip().startswith("DELEGATE:"):
                # Extract employee and task
                parts = line.replace("DELEGATE:", "").strip().split("-", 1)
                if len(parts) == 2:
                    employee_names = parts[0].strip()
                    task = parts[1].strip()
                    
                    # Route to employees
                    if "E1" in employee_names.upper():
                        event_callback(source="Manager", target="E1", content=task)
                        e1_response = await call_model(e1, task)
                        event_callback(source="E1", target="Manager", content=e1_response)
                        employee_responses["E1"] = e1_response
                    
                    if "E2" in employee_names.upper():
                        event_callback(source="Manager", target="E2", content=task)
                        e2_response = await call_model(e2, task)
                        event_callback(source="E2", target="Manager", content=e2_response)
                        employee_responses["E2"] = e2_response
                    
                    if "E3" in employee_names.upper():
                        event_callback(source="Manager", target="E3", content=task)
                        e3_response = await call_model(e3, task)
                        event_callback(source="E3", target="Manager", content=e3_response)
                        employee_responses["E3"] = e3_response
        
        # 4. Manager synthesizes employee responses
        if employee_responses:
            event_callback(source="System", target="Manager", content="Manager synthesizing employee responses...")
            
            synthesis_prompt = f"""
User's question: {user_message}

Employee responses:
{chr(10).join([f"{emp}: {resp}" for emp, resp in employee_responses.items()])}

Synthesize a comprehensive response for the user based on the employee inputs.
"""
            final_response = await call_model(manager, synthesis_prompt)
            event_callback(source="Manager", target="User", content=final_response)
            return final_response
        else:
            # Fallback if delegation parsing failed
            return manager_decision
    
    else:
        # Fallback: treat the whole response as direct
        event_callback(source="Manager", target="User", content=manager_decision)
        return manager_decision
