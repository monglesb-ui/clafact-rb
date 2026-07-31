"""clafact.pipeline 네임스페이스 shim.

이 프로젝트 폴더에는 `clafact/` 패키지 본체가 없고 `pipeline/`(clafact.pipeline에
해당하는 실제 코드)만 있다. detect.py 가 `from clafact.pipeline.parse import ...`
형태로 절대 임포트를 쓰므로, 이 __path__ 를 실제 pipeline/ 디렉터리로 돌려서
코드를 복사하지 않고 그대로 clafact.pipeline.* 로 임포트되게 한다.
"""
import pathlib

__path__ = [str(pathlib.Path(__file__).resolve().parents[2] / "pipeline")]
