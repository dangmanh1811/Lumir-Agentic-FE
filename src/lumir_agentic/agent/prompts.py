from ..utils.prompt_loader import render_prompt


def lumir_orchestrator_prompt(user_question: str, conversation_history: str = "", available_tools: list = None) -> str:
    """Main prompt for the Lumir orchestrating agent"""
    return render_prompt(
        "orchestrator",
        user_question=user_question,
        conversation_history=conversation_history,
        available_tools=available_tools or []
    )


def reasoning_prompt(user_question: str, conversation_history: str = "", user_profile: dict = None) -> str:
    """Prompt for reasoning step"""
    return render_prompt(
        "reasoning",
        user_question=user_question,
        conversation_history=conversation_history,
        user_profile=user_profile
    )


def planning_prompt(user_question: str, reasoning_result: str, available_tools: list, user_profile: dict = None) -> str:
    """Prompt for planning step"""
    return render_prompt(
        "planning",
        user_question=user_question,
        reasoning_result=reasoning_result,
        available_tools=available_tools,
        user_profile=user_profile
    )


def tool_execution_prompt(tool_name: str, parameters: dict, context: str) -> str:
    """Prompt for tool execution"""
    return render_prompt(
        "tool_execution",
        tool_name=tool_name,
        parameters=parameters,
        context=context
    )


def response_generation_prompt(user_question: str, conversation_history: str, tool_results: list, reasoning: str, language: str = "english", user_profile: dict = None) -> str:
    """Prompt for final response generation"""
    return render_prompt(
        "response_generation",
        user_question=user_question,
        conversation_history=conversation_history,
        tool_results=tool_results,
        reasoning=reasoning,
        language=language,
        user_profile=user_profile
    )