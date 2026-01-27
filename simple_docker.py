from batch_core.types import PathArg, cli_arg, MinimalComputeResources
from batch_worker import Container, function, logging

class PythonImage(Container):
    image = "python"
    tag: cli_arg[str] = "3.12-slim"

@function(
    compute=MinimalComputeResources,
    containers=[PythonImage],
)
def python_script(
    script: PathArg
):
    """
    Run a simple Python script inside a Docker container.
    Args:
        script: Path to the Python script to run
    Returns:
        dict: Result of the script execution
    """
    
    logging.info("Starting script execution: %s", script.path.name)
    script_run = PythonImage.run(
        command=f"python {script.path.name}",
        copy={script.url: "."},
        result_json_path="result.json",
    )

    if script_run.exit_code != 0:
        raise RuntimeError(
            f"Container script execution failed with exit code {script_run.exit_code}"
        )

    logging.info("Script execution complete")
    
    return {
        "exit_code": script_run.exit_code,
        "result": script_run.result_json,
    }
