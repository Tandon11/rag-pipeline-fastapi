from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, Query
from .queues.rq_client import redis_queue
from .workers.worker import process_query


rag_app = FastAPI()

@rag_app.get('/')
def root():
    return {
        "status": 'Server is up and running'
    }

@rag_app.post('/chat')
def chat(
        user_query: str = Query(..., description = "The chat query of user")
):
    # Injest user's query to a Redis Queue(rq) 
    job = redis_queue.enqueue(process_query, user_query)

    return { 
            "status": job.get_status(), 
            "job_id": job.get_id(), 
        }


@rag_app.get('/job-status')
def get_result(
        query_job_id: str = Query(..., description="Job Id")
):
    job = redis_queue.fetch_job(job_id = query_job_id)
    if job is None:
        return {"status": "not_found", "result": None}

    latest = job.latest_result()
    error = latest.exc_string if latest and latest.exc_string else job.exc_info
    
    return {
        "status": job.get_status(),  # queued | started | finished | failed
        "result": job.return_value(),
        "error": error
    }