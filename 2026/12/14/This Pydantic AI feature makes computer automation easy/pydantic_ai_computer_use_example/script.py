import sys

from pydantic_ai import Agent
from pydantic_ai_harness import ComputerUse, DockerContainer
from pydantic_ai.workspaces import WorkspaceRef

desktop = DockerContainer(
    image="agent-novnc",
    desktop=True,
    docker_args=["-p", "127.0.0.1:6080:6080"]
)

agent = Agent("openai:gpt-6.2-sol", capabilities=[desktop, ComputerUse()])

workspace = WorkspaceRef(provider="docker", id=sys.argv[1])

#result = agent.run_sync("Open a terminal, run start-novnc, and leave then terminal open.")
while task := input("Next task:" ):
    result = agent.run_sync(task, workspace=workspace)
    print(result.output)