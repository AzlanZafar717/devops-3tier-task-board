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
            sh '''
                TS=$(date +%s%N)
                SUMMARY_FILE=$(mktemp)
                {
                  echo "job=${JOB_NAME} build=${BUILD_NUMBER} result=${currentResult} app_host=${APP_HOST} app_url=${APP_URL}"
                  if [ -f deploy.log ]; then
                    echo "--- DEPLOY LOG (last 40 lines) ---"
                    tail -n 40 deploy.log
                  fi
                  if [ -f pytest.log ]; then
                    echo "--- PYTEST LOG (last 60 lines) ---"
                    tail -n 60 pytest.log
                  fi
                } > "$SUMMARY_FILE"

                MSG=$(python3 -c 'import json,sys; print(json.dumps(open(sys.argv[1]).read()))' "$SUMMARY_FILE")
                rm -f "$SUMMARY_FILE"

                curl -sf -X POST "${LOKI_URL}" \
                  -H "Content-Type: application/json" \
                  --data-raw "{\"streams\":[{\"stream\":{\"app\":\"${APP_LABEL}\",\"source\":\"jenkins-ci\",\"job\":\"${JOB_NAME}\",\"status\":\"${currentResult}\",\"target\":\"${APP_HOST}\"},\"values\":[[\"${TS}\",${MSG}]]}]}" || true
            '''
        }
    }
}
