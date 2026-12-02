from redis import Redis
from rq import Queue
from dotenv import load_dotenv

import os

load_dotenv()

redis_queue = Queue(connection = Redis(
    host = "localhost",
    port = "6379",
    password = os.getenv("REDIS_PASSWORD"),
))