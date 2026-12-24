import os
from collections.abc import Mapping

LOCAL_FLOW_CAP = 3
HOSTED_FLOW_CAP = 11
HOSTED_FLOW_CAP_ENV = "HOLON_HOSTED_FLOW_CAP"
_TRUTHY = frozenset({"1", "true", "yes", "on"})


def effective_max_concurrent_flows(explicit: int | None, env: Mapping[str, str] | None = None) -> int | None:
    if explicit is not None:
        return explicit
    active_env = os.environ if env is None else env
    if str(active_env.get("HOLON_LOCAL_LLM", "")).strip().lower() in _TRUTHY:
        return LOCAL_FLOW_CAP
    if str(active_env.get(HOSTED_FLOW_CAP_ENV, "")).strip():
        return None
    return HOSTED_FLOW_CAP
