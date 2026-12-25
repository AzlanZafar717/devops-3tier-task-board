pipeline {
    agent any

    environment {
        APP_HOST  = '13.60.157.95'
        APP_USER  = 'ubuntu'
        APP_DIR   = '/home/ubuntu/devops-3tier-task-board'
        APP_URL   = 'http://13.60.157.95'
        LOKI_URL  = 'http://127.0.0.1:3100/loki/api/v1/push'
        APP_LABEL = '3tier-task-board'
    }

    stages {
        stage('Deploy') {
            steps {
                sh '''
                    set -e
                    ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new ${APP_USER}@${APP_HOST} "
                        cd ${APP_DIR} &&
                        git pull --ff-only &&
                        docker compose up -d --build
                    " | tee deploy.log
                '''
            }
        }

        stage('Selenium UI Smoke Test') {
            steps {
                sh '''
                    set -e
                    rm -f selenium_failure.png pytest.log
                    if [ -x /home/ubuntu/.venvs/selenium/bin/python ] && /home/ubuntu/.venvs/selenium/bin/python -c "import selenium, pytest" >/dev/null 2>&1; then
                        PYTHON_BIN=/home/ubuntu/.venvs/selenium/bin/python
                    else
                        python3 -m venv .venv-selenium
                        .venv-selenium/bin/pip install -q --upgrade pip
                        .venv-selenium/bin/pip install -q selenium pytest
                        PYTHON_BIN=.venv-selenium/bin/python
                    fi
                    "$PYTHON_BIN" -m pytest tests/test_ui.py 2>&1 | tee pytest.log
                '''
            }
            post {
                failure {
                    archiveArtifacts artifacts: 'selenium_failure.png', allowEmptyArchive: true
                }
            }
        }
    }

    post {
        always {
            script {
                def buildStatus = currentBuild.currentResult ?: 'UNKNOWN'
                withEnv(["BUILD_STATUS=${buildStatus}"]) {
                    sh '''
                        TS=$(date +%s%N)
                        PY_SCRIPT=$(mktemp /tmp/loki_payload.XXXXXX.py)
                        PAYLOAD_FILE=$(mktemp /tmp/loki_payload.XXXXXX.json)
                        RESP_FILE=$(mktemp /tmp/loki_resp.XXXXXX.txt)

                        cat <<'PY' > "$PY_SCRIPT"
import json, os, sys

ts, status, job, build_num, app_host, app_url = sys.argv[1:7]

def tail_file(path, n):
    if not os.path.exists(path):
        return ""
    with open(path, "r", errors="replace") as f:
        return "".join(f.readlines()[-n:])

parts = [
    f"job={job} build={build_num} result={status} app_host={app_host} app_url={app_url}",
    "--- DEPLOY LOG (last 40 lines) ---",
    tail_file("deploy.log", 40),
    "--- PYTEST LOG (last 60 lines) ---",
    tail_file("pytest.log", 60),
]

payload = {
    "streams": [{
        "stream": {
            "app": os.environ.get("APP_LABEL", "3tier-task-board"),
            "source": "jenkins-ci",
            "job": job,
            "status": status,
            "target": app_host,
        },
        "values": [[ts, "\n".join(parts)]],
    }]
}
print(json.dumps(payload))
PY

                        python3 "$PY_SCRIPT" "$TS" "$BUILD_STATUS" "$JOB_NAME" "$BUILD_NUMBER" "$APP_HOST" "$APP_URL" > "$PAYLOAD_FILE"

                        STATUS_CODE=$(curl -s -o "$RESP_FILE" -w "%{http_code}" \
                            -X POST "${LOKI_URL}" \
                            -H "Content-Type: application/json" \
                            --data-binary @"$PAYLOAD_FILE" || true)

                        echo "Loki HTTP status: ${STATUS_CODE}"
                        if [ -s "$RESP_FILE" ]; then
                            cat "$RESP_FILE"
                        fi
                        rm -f "$PY_SCRIPT" "$PAYLOAD_FILE" "$RESP_FILE"
                    '''
                }
            }
        }
    }
}
