"""Verificações do repositório entregue (passo 15 do fluxo do avaliador)."""

import re
import subprocess
import tomllib

from aurora.config import RAIZ


def git(*args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(RAIZ), *args], capture_output=True, text=True, check=True
    ).stdout


def test_adk_com_versao_exata():
    projeto = tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))
    (adk,) = [d for d in projeto["project"]["dependencies"] if d.startswith("google-adk")]
    assert re.fullmatch(r"google-adk==2\.(\d+)\.\d+", adk)
    assert int(adk.split(".")[1]) >= 2


def test_dados_iguais_aos_do_repositorio_base():
    primeiro = git("rev-list", "--max-parents=0", "HEAD").strip()
    assert git("diff", primeiro, "--", "dados") == ""
    assert git("status", "--porcelain", "--", "dados") == ""


def test_nenhuma_chave_versionada():
    assert ".env" not in git("ls-files").splitlines()
    exemplo = (RAIZ / ".env.example").read_text(encoding="utf-8").split()
    assert exemplo and all(linha.endswith("=") for linha in exemplo if "=" in linha)
    assert re.search(r"AIza[0-9A-Za-z_-]{30}", git("log", "-p", "--all")) is None


def test_trechos_citados_no_readme_existem():
    """Cada bloco de código precedido por `<!-- trecho: arquivo -->` está no arquivo."""
    readme = (RAIZ / "README.md").read_text(encoding="utf-8")
    trechos = re.findall(r"<!-- trecho: (\S+) -->\n```python\n(.*?)\n```", readme, re.S)
    assert len({arquivo for arquivo, _ in trechos}) >= 4
    for arquivo, trecho in trechos:
        assert trecho in (RAIZ / arquivo).read_text(encoding="utf-8"), (arquivo, trecho)
