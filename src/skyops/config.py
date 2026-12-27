import os
import pathlib

import yaml
from dotenv import load_dotenv

load_dotenv()
_raw = yaml.safe_load((pathlib.Path(__file__).parents[2] / "configs" / "config.yaml").read_text())


class _Cfg:
    catalog = os.getenv("SKYOPS_CATALOG", _raw["catalog"])
    schema = _raw["schema"]
    llm_endpoint = os.getenv("SKYOPS_LLM_ENDPOINT", _raw["llm_endpoint"])
    embedding_model = _raw["embedding_model"]
    vs_endpoint = _raw["vs_endpoint"]
    warehouse_id = os.getenv("SKYOPS_WAREHOUSE_ID", "")

    @property
    def vs_index(self):
        return f"{self.catalog}.{self.schema}.policy_chunks_index"


cfg = _Cfg()


def T(name: str) -> str:
    return f"{cfg.catalog}.{cfg.schema}.{name}"
