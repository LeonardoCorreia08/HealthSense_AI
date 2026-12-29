"""Espera o teste terminar e confere os números do resultado."""

import json
import sys
import time
import urllib.error
import urllib.request

URL = "http://localhost:8080/api/v1/summary"
EXPECTED = {
    "total_attempts": 6,
    "readings_processed": 4,
    "processed": 4,
    "duplicates": 1,
    "invalid": 1,
    "dead_letter_queue": 1,
}


def main() -> int:
    deadline = time.monotonic() + 60
    last = None
    while time.monotonic() < deadline:
        try:
            request = urllib.request.Request(URL, headers={"X-Student-ID": "1619"})
            with urllib.request.urlopen(request, timeout=4) as response:
                last = json.load(response)
            if all(last.get(key) == value for key, value in EXPECTED.items()):
                print(json.dumps(last, indent=2, ensure_ascii=False))
                print("CENARIO_VALIDADO identificador=" + str(last["student_id"]))
                return 0
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            print("AGUARDANDO_RESULTADO: " + str(exc))
        time.sleep(0.5)

    print("TEMPO_ESGOTADO: o processamento não terminou como esperado.", file=sys.stderr)
    if last is not None:
        print(json.dumps(last, indent=2, ensure_ascii=False), file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
