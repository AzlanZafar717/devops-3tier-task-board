pipeline {
    agent any

    environment {
        APP_HOST      = '51.20.4.237'
        APP_USER      = 'ubuntu'
        APP_DIR       = '/home/ubuntu/devops-3tier-task-board'
        APP_URL       = 'http://51.20.4.237'
        LOKI_URL      = 'http://127.0.0.1:3100/loki/api/v1/push'
        APP_LABEL     = '3tier-task-board'
        TRIVY_CACHE   = '/var/lib/jenkins/.cache/trivy'
        SONAR_URL     = 'http://16.170.140.171:9000'
        SONAR_SCANNER = 'sonarsource/sonar-scanner-cli'
    }

    stages {
        stage('Trivy Security Scan') {
            steps {
                sh '''
                    set -e
                    rm -rf trivy-reports
                    mkdir -p trivy-reports

                    trivy --config "" --cache-dir "${TRIVY_CACHE}" fs \
                      --scanners vuln,misconfig,secret \
                      --severity HIGH,CRITICAL \
                      --exit-code 0 \
                      --format table \
                      --output trivy-reports/fs-report.txt .

                    : > trivy-reports/images-report.txt
                    for img in nginx:1.27-alpine python:3.12-slim; do
                        {
                            echo "=== ${img} ==="
                            trivy --config "" --cache-dir "${TRIVY_CACHE}" image \
                              --severity HIGH,CRITICAL \
                              --exit-code 0 \
                              --format table "${img}"
                            echo ""
                        } >> trivy-reports/images-report.txt
                    done

                    echo "--- FILESYSTEM SCAN ---"
                    cat trivy-reports/fs-report.txt
                    echo "--- IMAGE SCAN (TAIL) ---"
                    tail -n 60 trivy-reports/images-report.txt
                '''
            }
            post {
                always {
                    archiveArtifacts artifacts: 'trivy-reports/*.txt', allowEmptyArchive: true
                }
            }
        }

        stage('SonarQube Analysis') {
            steps {
                withCredentials([string(credentialsId: 'sonar-token', variable: 'SONAR_TOKEN')]) {
                    sh '''
                        set -e
                        rm -f sonar.log
                        docker run --rm \
                          -e SONAR_HOST_URL="${SONAR_URL}" \
                          -e SONAR_TOKEN="${SONAR_TOKEN}" \
                          -v "${WORKSPACE}:/usr/src" \
                          "${SONAR_SCANNER}" 2>&1 | tee sonar.log
                    '''
                }
            }
            post {
                always {
                    archiveArtifacts artifacts: 'sonar.log', allowEmptyArchive: true
                }
            }
        }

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
                    APP_URL="${APP_URL}" BASE_URL="${APP_URL}" "$PYTHON_BIN" -m pytest tests/test_ui.py 2>&1 | tee pytest.log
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
    "--- SONAR LOG (last 30 lines) ---", tail("sonar.log", 30),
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
