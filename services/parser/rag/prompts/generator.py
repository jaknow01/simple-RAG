"""
Prompt generator adapter for deepdoc compatibility.

Provides prompt templates for vision LLM operations.
"""


def vision_llm_describe_prompt(language: str = "English") -> str:
    """
    Generate a prompt for describing images using vision LLM.

    Args:
        language: Target language for the description

    Returns:
        Prompt string for vision model
    """
    return f"""Please describe this image in detail. Focus on:
1. The main content and subject matter
2. Any text visible in the image
3. Layout and structure if it's a document or diagram
4. Key information that would be useful for understanding the context

Provide the description in {language}. Be concise but comprehensive."""


def keyword_extraction_prompt(text: str, count: int = 5) -> str:
    """
    Generate a prompt for extracting keywords from text.

    Args:
        text: Text to extract keywords from
        count: Number of keywords to extract

    Returns:
        Prompt string for keyword extraction
    """
    return f"""Extract the {count} most important keywords from the following text.
Return only the keywords, separated by commas.

Text:
{text}

Keywords:"""


def question_proposal_prompt(text: str, count: int = 3) -> str:
    """
    Generate a prompt for proposing questions about text.

    Args:
        text: Text to generate questions for
        count: Number of questions to generate

    Returns:
        Prompt string for question generation
    """
    return f"""Based on the following text, propose {count} relevant questions that could be answered using this information.

Text:
{text}

Questions:"""
