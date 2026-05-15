현재 프로젝트는 PHP 기반의 프로그램을 파이썬 기반으로 새롭게 만드는 것입니다.

다만 기존 PHP 코드를 분석해 파이썬 프로그램을 만들때 사용합니다.

파이썬 환경은 uv를 사용합니다.

```
uv init --package
uv add <package_name>
uv remove <package_name>
uv run program_file.py
```

주요 환경으로 flask, python 3.14, sqlalchemy, postgresql(docker base)를 사용합니다.

현재 PHP 코드는 5.x 입니다.
