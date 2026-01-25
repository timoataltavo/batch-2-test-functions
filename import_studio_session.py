from pathlib import Path
from typing import Annotated

from batch_core.types import ComputeResources, PathArg, PathArgSpec, cli_arg
from batch_worker import Container, TempDisk, function, logging

class ImportComputeResources(ComputeResources):
    cpu_cores = 2
    mem_gb: cli_arg[float] = 8.0
    gpus = 0
    gpu_types = None

class ShardDisk(TempDisk):
    size_gb: cli_arg[float] = 10

class StudioImportImage(Container):
    image = "studio_import"
    tag: cli_arg[str] = "latest"

def import_config_selector(path: Path) -> list[Path]:
    if not path.exists():
        raise FileNotFoundError(f"Import configuration file not found: {path}")
    if not path.is_file():
        raise ValueError("Import configuration path must be a file")    
    if path.suffix != ".json":
        raise ValueError("Import configuration file must be a .json file")
    return [path]

@function(
    compute=ImportComputeResources,
    local_disks=[ShardDisk],
    containers=[StudioImportImage],
)
def import_studio_session(
    session_id: str,
    import_config: Annotated[PathArg, PathArgSpec(selector=import_config_selector)],
    import_args: str = "",
):
    """
    Import a studio session using the specified import configuration and arguments.
    Args:
        session_id: ID of the session to import
        import_config: Path to the studio import configuration file
        import_args: Additional arguments for the import script
    Returns:
        dict: Result of the import operation
    """
    
    logging.info("Starting import for session %s", session_id)
    import_run = StudioImportImage.run(
        command=f"altavo_studio_import --session {session_id} --config {import_config.path.name} {import_args}",
        copy={import_config.url: "."},
        mount={ShardDisk: "/shards"},
    )

    if import_run.exit_code != 0:
        raise RuntimeError(
            f"Container import failed with exit code {import_run.exit_code}"
        )

    logging.info("Import complete, uploading results for session %s", session_id)
    upload_run = StudioImportImage.run(
        command=f"altavo_upload_results --source /workspace/imported_session --destination studio_sessions/{session_id}/",
        mount={ShardDisk: "/shards"},
    )
    
    if upload_run.exit_code != 0:
        raise RuntimeError(f"Upload failed with exit code {upload_run.exit_code}")
    
    return {
        "imported_ids": import_run['result_ids'],
        "uploaded_ids": upload_run['result_ids'],
    }
