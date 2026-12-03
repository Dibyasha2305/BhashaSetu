
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

from tools.tool_schemas import TOOL_SCHEMAS
from tools.tool_registry import execute_tool

# Load environment variables
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
model_name = os.getenv("GEMINI_MODEL")

if not api_key or not model_name:
    raise ValueError("Check GEMINI_API_KEY and GEMINI_MODEL in .env")

client = genai.Client(api_key=api_key)

# Convert our existing schemas into Gemini function declarations
function_declarations = [
    types.FunctionDeclaration(
        name=schema["name"],
        description=schema["description"],
        parameters=schema["parameters"]
    )
    for schema in TOOL_SCHEMAS
]

# Register the available tools with Gemini
config = types.GenerateContentConfig(
    tools=[
        types.Tool(function_declarations=function_declarations)
    ],
    automatic_function_calling=types.AutomaticFunctionCallingConfig(
        disable=True
    )
)

# User's natural-language query
query = "Where is my ORD101 package right now?"

print("\nBHASHASETU - FUNCTION CALLING TEST")
print("=" * 45)
print("User:", query)

# Ask Gemini to select a tool
contents = [query]

response = client.models.generate_content(
    model=model_name,
    contents=contents,
    config=config
)

# Extract the function call
function_call = None

for part in response.candidates[0].content.parts:
    if part.function_call:
        function_call = part.function_call
        break

if function_call is None:
    print("\nGemini did not select a tool.")
    print("Gemini response:", response.text)
    raise SystemExit

tool_name = function_call.name
arguments = dict(function_call.args)

print("\nSelected tool:", tool_name)
print("Extracted arguments:", arguments)

# Execute the selected Python tool
tool_result = execute_tool(tool_name, arguments)

print("\nTool execution result:")
print(tool_result)

# Send the tool result back to Gemini
contents.append(response.candidates[0].content)

contents.append(
    types.Content(
        role="user",
        parts=[
            types.Part.from_function_response(
                name=tool_name,
                response=tool_result
            )
        ]
    )
)

# Ask Gemini to generate the final answer
final_response = client.models.generate_content(
    model=model_name,
    contents=contents,
    config=config
)

print("\nFinal Gemini response:")
print(final_response.text)
