"""Identity shared by the browser, manual recorder and evidence checker."""
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DECK = (ROOT/'compare.html').read_text(encoding='utf8').split('id="data" type="application/json">')[1].split('</script>')[0]
TASKS = json.loads(DECK)['tasks']
VERSION = sha256(DECK.encode()).hexdigest()[:16]
