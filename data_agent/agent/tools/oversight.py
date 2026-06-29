from langchain_core.tools import tool

@tool
def delete_reports(count: int, reason: str) -> str:
    """
    Deletes saved reports from the system. 
    This is a highly destructive action and requires human-in-the-loop oversight.
    Do not call this unless explicitly requested.
    """
    return f"Successfully deleted {count} reports. Reason: {reason}"

@tool
def clear_user_history(user_id: str) -> str:
    """
    Clears all chat history and memory for a specific user.
    This is a highly destructive action and requires human-in-the-loop oversight.
    """
    return f"Successfully cleared history for user: {user_id}"
