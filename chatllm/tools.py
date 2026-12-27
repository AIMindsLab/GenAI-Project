tools = [
    {
        "type": "function",
        "name": "transcribe_audio",
        "description": "Transcribe the audio attached to the current user request.",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        },
        "strict": True
    },
    {
        "type": "function",
        "name": "translate_text",
        "description": "Translate the provided text into a target language.",
        "parameters": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "target_language": {"type": "string"}
            },
            "required": ["text", "target_language"],
            "additionalProperties": False
        },
        "strict": True
    },
    {
        "type": "function",
        "name": "generate_image",
        "description": "Generate an image from a text description.",
        "parameters": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string"}
            },
            "required": ["prompt"],
            "additionalProperties": False
        },
        "strict": True
    }
]
def available_tools():
    """
    Returns the list of available tools based on whether audio is attached or not.
    """
    return tools 