import os
from dotenv import load_dotenv

load_dotenv()

ES_CLOUD_ID = os.getenv("ES_CLOUD_ID")
ES_API_KEY = os.getenv("ES_API_KEY")
ES_INDEX = os.getenv("ES_INDEX", "impact-climatique-madagascar")
ES_HOST = os.getenv("HOSTS")