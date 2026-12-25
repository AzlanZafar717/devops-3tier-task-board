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
                def statusLabel = currentBuild.currentResult ?: 'UNKNOWN'
                withEnv(["BUILD_STATUS=${statusLabel}"]) {
                    sh '''
                        TS=$(date +%s%N)
                        PAYLOAD=$(python3 -c '
import json, sys
def tail(p, n):
    try:
        with open(p, "r", errors="replace") as f:
            return "".join(f.readlines()[-n:])
    except FileNotFoundError:
        return ""
ts, status, job, build, host, url, app = sys.argv[1:8]
msg = "\\n".join([
    f"job={job} build={build} result={status} app_host={host} app_url={url}",
    "--- DEPLOY LOG (last 40 lines) ---", tail("deploy.log", 40),
    "--- PYTEST LOG (last 60 lines) ---", tail("pytest.log", 60),
])
print(json.dumps({
    "streams": [{
        "stream": {"app": app, "source": "jenkins-ci", "job": job, "status": status, "target": host},
        "values": [[ts, msg]],
    }]
}))
' "$TS" "$BUILD_STATUS" "$JOB_NAME" "$BUILD_NUMBER" "$APP_HOST" "$APP_URL" "$APP_LABEL")
                        curl -i -s -X POST "${LOKI_URL}" \
                          -H "Content-Type: application/json" \
                          --data-binary "$PAYLOAD" || true
                    '''
                }
            }
        }
    }
}
