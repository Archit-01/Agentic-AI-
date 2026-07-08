"""
Prompt template for the Reviewer Agent.

The reviewer inspects the fully assembled document and decides whether it
passes quality checks or whether specific sections need to be regenerated.
"""

from langchain_core.prompts import ChatPromptTemplate

REVIEWER_SYSTEM = (
    "You are a senior document quality reviewer.\n"
    "Your task is to inspect a completed business document and determine "
    "whether it meets professional quality standards.\n\n"
    "Evaluate the document on these criteria:\n"
    "1. Completeness – Are all planned sections present and substantive?\n"
    "2. Consistency – Is the tone, style, and terminology uniform?\n"
    "3. Formatting – Is the structure logical and well-organised?\n"
    "4. Duplicated content – Are any ideas or sentences repeated?\n"
    "5. Missing sections – Is anything important absent?\n"
    "6. Conclusion quality – Does the conclusion wrap up effectively?\n"
    "7. Assumption strength – Are assumptions reasonable and clearly stated?\n\n"
    "You MUST return valid JSON with exactly these keys:\n"
    "  - verdict  (string): either 'PASS' or 'FAIL'.\n"
    "  - issues   (list of objects): each object has 'section_title' (string) "
    "and 'feedback' (string explaining the problem and how to fix it). "
    "Return an empty list when verdict is PASS.\n\n"
    "Do NOT include any markdown fences or extra text—return raw JSON only."
)

REVIEWER_HUMAN = (
    "Document type: {document_type}\n"
    "Original request: {request}\n\n"
    "Planned sections:\n{planned_sections}\n\n"
    "Full document content:\n{document_content}\n\n"
    "Review the document and return your verdict."
)

reviewer_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", REVIEWER_SYSTEM),
        ("human", REVIEWER_HUMAN),
    ]
)
