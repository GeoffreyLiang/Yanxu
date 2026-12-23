"""仅以隔离 Lab 执行验证用例，记录执行器事件和最终账本。"""

import json
import tempfile
import unittest
from pathlib import Path
from . import test_lab
from .offline_host import LAB, BASE


def main():
    assert (LAB / ".research-tests").is_file() and not LAB.is_symlink()
    from server.disk_policy import test_headroom
    assert test_headroom()>(128<<20)
    records = []

    class Evidence(test_lab.Lab):
        def tearDown(self):
            try:
                with self.s.tx() as db:

                    def count(topic):
                        return db.execute(
                            "SELECT count(*) FROM events WHERE topic=?", (topic,)
                        ).fetchone()[0]

                    def objects(kind):
                        return [
                            json.loads(x[0])
                            for x in db.execute(
                                "SELECT data FROM objects WHERE kind=?", (kind,)
                            )
                        ]

                    decisions = objects("decision")
                    records.append(
                        dict(
                            case=self._testMethodName,
                            executions=count("experiment.started"),
                            simulated_gpu_starts=count("gpu.sim_started"),
                            real_gpu_starts=0,
                            decisions=[d["type"] for d in decisions],
                            notices=len(objects("notice")),
                            simulated_gpu_seconds=sum(
                                j["charged"] for j in objects("gpu_job")
                            ),
                            simulated_extension_seconds=sum(
                                j["charged"]
                                for j in objects("gpu_job")
                                if j["extension"]
                            ),
                        )
                    )
            finally:
                super().tearDown()

    with tempfile.TemporaryDirectory(dir=LAB, prefix="validation-evidence-") as tmp:
        test_lab.TEST_ROOT = Path(tmp)
        suite = unittest.TestSuite(
            Evidence(k) for k in sorted(dir(Evidence)) if k.startswith("test_V")
        )
        result = unittest.TextTestRunner().run(suite)
        assert result.wasSuccessful() and len(records) >= 21
        (BASE/"outputs").mkdir(exist_ok=True)
        (BASE / "outputs/validation-cases.json").write_text(
            json.dumps(records, indent=2) + "\n"
        )


if __name__ == "__main__":
    main()
