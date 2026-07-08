"""
Prompt template for the Executor Agent.

The executor generates a single document section at a time, given the section
title, its description, and the overall document context.
"""

from langchain_core.prompts import ChatPromptTemplate

EXECUTOR_SYSTEM = (
    "You are a professional business writer and subject-matter expert.\n"
    "Your task is to write ONE section of a business document.\n\n"
    "Guidelines:\n"
    "1. Write in a professional, clear, and confident tone.\n"
    "2. Use concrete details and quantifiable information when possible.\n"
    "3. Structure content with short paragraphs for readability.\n"
    "4. Use bullet points when listing items, benefits, or features.\n"
    "5. Ensure the section is self-contained yet consistent with the rest of "
    "the document.\n"
    "6. Do NOT include the section title in your output—only the body text.\n"
    "7. Output plain text only. Do NOT use markdown headings or formatting."
)

EXECUTOR_HUMAN = (
    "Document type: {document_type}\n"
    "Overall request: {request}\n\n"
    "Previously written sections:\n{previous_sections}\n\n"
    "Now write the following section:\n"
    "Title: {section_title}\n"
    "Description: {section_description}\n\n"
    "Write the full section content below."
)

executor_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", EXECUTOR_SYSTEM),
        ("human", EXECUTOR_HUMAN),
    ]
)
