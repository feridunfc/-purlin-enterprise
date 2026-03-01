import json
import subprocess
import sys

def test_golden_case_001():
    proc = subprocess.run(
        [
            "curl",
            "-s",
            "-X", "POST",
            "http://127.0.0.1:8001/calculate",
            "-H", "Content-Type: application/json",
            "-d", "@/opt/purlin/test_inputs/golden_input_001.json"
        ],
        capture_output=True,
        text=True
    )

    if proc.returncode != 0:
        print("Curl failed")
        print(proc.stderr)
        sys.exit(1)

    result = json.loads(proc.stdout)

    with open("/opt/purlin/golden_outputs/golden_output_001.json") as f:
        expected = json.load(f)

    assert result["design"]["uls"]["status"] == expected["design"]["uls"]["status"]
    assert abs(
        result["design"]["uls"]["max_utilization"]
        - expected["design"]["uls"]["max_utilization"]
    ) < 1e-6


if __name__ == "__main__":
    test_golden_case_001()
    print("✅ GOLDEN TEST 001 PASSED")
