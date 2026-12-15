from pydantic import BaseModel
from typing import Optional


class Step(BaseModel):
    id: str = ""               
    type: str = "task"
    name: str
    actor: Optional[str] = None
    sla: Optional[str] = None


class ProcessModel(BaseModel):
    process_id: str = "process"
    name: str = "Процесс"
    roles: list[str] = []
    steps: list[Step] = []
    flows: list[list[str]] = []