import packaging.version
from lerobot.datasets import utils
from huggingface_hub.errors import OfflineModeIsEnabled

original_get_repo_versions = utils.get_repo_versions

def patched_get_repo_versions(repo_id: str):
    try:
        return original_get_repo_versions(repo_id)
    except (OfflineModeIsEnabled, ConnectionError):
        # In offline mode or connection error, return a mock version compatible with everything
        # Assuming codebase version v3.0 for Pi0.5 (based on info.json)
        print(f"[Patch] Offline mode detected. Returning mock versions for {repo_id}")
        return [packaging.version.parse("v3.0"), packaging.version.parse("v2.0")]

utils.get_repo_versions = patched_get_repo_versions
print("[Patch] Applied offline mode patch to lerobot.datasets.utils.get_repo_versions")
