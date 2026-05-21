import os
import dotenv
from azure.core.credentials import AzureKeyCredential
from autogen_ext.models.azure import AzureAIChatCompletionClient

dotenv.load_dotenv()

model_client = AzureAIChatCompletionClient(
            model="GPT-4o",
             endpoint="https://models.github.ai/inference",
            # To authenticate with the model you will need to generate a personal access token (PAT) in your GitHub settings.
            # Create your PAT token by following instructions here: https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens
            credential=AzureKeyCredential(os.environ["GITHUB_TOKEN"]),
            model_info={
                "json_output": False,
                "function_calling": True,
                "vision": True,
                "family": "unknown",
                "structured_output": False,
            },
    )