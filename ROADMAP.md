# DevOps 로드맵 — kma-weather 서버 운영하기

인프라 엔지니어 → DevOps 전환용 포트폴리오. 새 앱을 만들지 않고, 이미 있는 `kma-weather` FastAPI 서버를
**빌드 → 배포 → 운영**하는 과정을 단계별로 직접 해본다.

- 할 일을 끝내면 `- [ ]` 를 `- [x]` 로 바꾼다. (Claude에게 "○○ 끝났어 체크해줘"라고 해도 된다)
- Claude Code를 켤 때마다 지금 단계와 남은 할 일을 알려준다 (`.claude/hooks/session-start.sh`).
- 단계가 끝날 때마다 README에 구성도와 "왜 이렇게 했는지"를 남긴다 → 그대로 포트폴리오가 된다.

## 1단계: Docker로 서버 컨테이너화 (비용 0원)
- [ ] Docker Desktop 설치하고 `docker run hello-world` 성공시키기
- [ ] 서버용 `Dockerfile` 작성 (python:3.13-slim, `pip install .[server]`, `uvicorn` 실행)
- [ ] `.dockerignore` 작성 (.venv, tests, .git 등 제외)
- [ ] `docker build` 후 `docker run -e KMA_SERVICE_KEY=... -p 8000:8000` 으로 `/docs` 열어보기
- [ ] 멀티스테이지 빌드 + non-root 사용자로 이미지 크기·보안 개선, `docker images`로 크기 비교
- [ ] `docker-compose.yml` 로 한 줄 실행 (`docker compose up`)
- [ ] GitHub Actions에서 이미지 빌드 후 GHCR(ghcr.io)에 자동 push
- [ ] README에 "Docker로 실행하기" 섹션 추가

## 2단계: Terraform으로 클라우드 인프라를 코드로 (Render 탈출)
- [ ] 클라우드 고르기 (AWS 또는 GCP) + 무료 티어 계정 만들고 **예산 알림** 설정
- [ ] Terraform 설치, `terraform init / plan / apply / destroy` 흐름 익히기
- [ ] VPC·서브넷·보안그룹(방화벽)을 Terraform으로 만들기
- [ ] VM 1대 만들고 Docker 설치 후 GHCR 이미지 실행 (user_data / startup script)
- [ ] Terraform state를 원격(S3 또는 GCS)에 저장
- [ ] 서비스키는 코드에 넣지 말고 Secret Manager / SSM Parameter Store 로 관리
- [ ] GitHub Actions에서 `terraform plan` 자동 실행 (PR에 결과 표시)
- [ ] 다 확인했으면 `terraform destroy` 로 비용 정리하는 습관 들이기

## 3단계: Kubernetes에 올리기
- [ ] 로컬 클러스터 띄우기 (k3d 또는 kind), `kubectl get nodes`
- [ ] Deployment + Service 매니페스트 작성해서 서버 띄우기
- [ ] 서비스키를 Secret으로, 설정을 ConfigMap으로 분리
- [ ] readiness/liveness probe 추가 (헬스체크 엔드포인트 필요하면 서버에 `/health` 추가)
- [ ] Ingress로 도메인/경로 연결
- [ ] HPA(자동 확장) 설정하고 부하 줘서 파드 늘어나는 것 확인
- [ ] 매니페스트를 Helm 차트로 묶기 (`helm install`)

## 4단계: GitOps (ArgoCD)
- [ ] 클러스터에 ArgoCD 설치, 웹 UI 접속
- [ ] 배포 설정(Helm values)을 git으로 관리하고 ArgoCD Application 등록
- [ ] CI가 새 이미지 태그를 values에 커밋 → ArgoCD가 자동 반영되는 흐름 만들기
- [ ] 일부러 잘못된 버전 배포 후 git revert로 롤백해보기

## 5단계: 모니터링 · 운영 (Prometheus + Grafana)
- [ ] kube-prometheus-stack(Helm) 설치
- [ ] 서버에 `/metrics` 추가 (요청 수, 응답 시간, 기상청 API 오류 수)
- [ ] Grafana 대시보드 만들기 (요청량, p95 지연, 오류율)
- [ ] 알림 규칙: 오류율이 높거나 서버가 죽으면 디스코드/슬랙으로 알림
- [ ] 로그 수집 (Loki) 붙여서 대시보드에서 로그 보기
- [ ] 장애 회고 문서 1개 써보기 (일부러 장애 내고 → 감지 → 복구 → 회고)
