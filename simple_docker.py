from batch_core.types import PathArg, cli_arg, MinimalComputeResources
from batch_worker import Container, function, logging, await_function, TempDisk


class PythonImage(Container):
    image = "python"
    tag: cli_arg[str] = "acrbatchdevkapf.azurecr.io/pythonenv:latest"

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
        "result": script_run.result,
    }


@function
def N_python_script(script: PathArg, N: int):
    """
    Run the python_script function N times.
    Args:
        script: Path to the Python script to run
        N: Number of times to run the script
    Returns:
        dict: Aggregated results of the script executions    
    """
    
    runs = []
    logging.info("Starting to run the script %d times", N)
    for i in range(N):
        run = python_script.run_async(script=script)
        runs.append(run)
    
    results = await_function(runs)

    output_dict = [
        {
            "success": r.success,
            "error": r.error,
            "result": r.result,
        }
        for r in results
    ]

    return {
        "total_runs": N,
        "results": output_dict,
    }


class WRTemp(TempDisk):
    size_gb: float = 1.0

@function(
    compute=MinimalComputeResources,
    containers=[PythonImage],
    disks=[WRTemp],
)
def write_read_script(write_script: PathArg, read_script: PathArg):
    """
    A script writes to disk and the other reads it back.
    Args:
        write_script: Path to the script that writes data
        read_script: Path to the script that reads data
    Returns:
        dict: Results of read script
        
    """
    
    logging.info("Running write script: %s", write_script.path.name)
    
    write_result = PythonImage.run(
        command=f"python {write_script.path.name} --output_path /data/ --result result.json",
        copy={write_script.url: "."},
        result_json_path="result.json",
        mount={WRTemp: "/data"},
        stdout_handler=logging.info,
        stderr_handler=logging.error,
    )
    
    logging.info("Write script completed with exit code: %d", write_result.exit_code)    
    
    read_result = PythonImage.run(
        command=f"python {read_script.path.name} --input_file {write_result.result['output_file']} --result result.json",
        copy={read_script.url: "."},
        result_json_path="result.json",
        mount={WRTemp: "/data"},        
        stdout_handler=logging.info,
        stderr_handler=logging.error,
    )
    
    logging.info("Read script completed with exit code: %d", read_result.exit_code)
    
    return {
        "read_result": read_result.result
    }