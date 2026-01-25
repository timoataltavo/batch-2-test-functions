from typing import Annotated

from batch_core.types import PathArg, PathArgSpec
from batch_worker import await_function, function
from functions.import_studio_session import import_config_selector, import_studio_session


@function
def import_studio_sessions(
    session_ids: list[str],
    import_config: Annotated[PathArg, PathArgSpec(selector=import_config_selector)],
    import_args: str = "",
):
    """
    Import multiple studio sessions using the specified import configuration and arguments.
    Args:
        session_ids: List of session IDs to import
        import_config: Path to the studio import configuration file
        import_args: Additional arguments for the import script
    Returns:
        dict: Aggregated result of the import operations
    """
    
    function_runs = []
    for session_id in session_ids:
        function_run = import_studio_session.run_async(
            session_id=session_id,
            import_config=import_config,
            import_args=import_args,
        )
        function_runs.append(function_run)

    results = await_function(function_runs)

    imported_shards = []
    uploaded_shards = []
    for result in results:
        imported_shards.extend(result["imported_ids"])
        uploaded_shards.extend(result["uploaded_ids"])

    return {
        "imported_ids": imported_shards,
        "uploaded_ids": uploaded_shards,
    }
