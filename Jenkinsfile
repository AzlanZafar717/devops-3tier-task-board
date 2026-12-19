pipeline {
    agent any

    environment {
        APP_HOST = '13.60.157.95'
        APP_USER = 'ubuntu'
        APP_DIR  = '/home/ubuntu/devops-3tier-task-board'
        APP_URL  = 'http://13.60.157.95'
    }

    stages {
        stage('Deploy') {
            steps {
                sh '''
                    ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new ${APP_USER}@${APP_HOST} "
                        cd ${APP_DIR} &&
                        git pull --ff-only &&
                        docker compose up -d --build
                    "
                '''
            }
        }

        stage('Selenium UI Smoke Test') {
            steps {
                sh '''
                    set -e
                    rm -f selenium_failure.png
                    if [ -x /home/ubuntu/.venvs/selenium/bin/python ] && /home/ubuntu/.venvs/selenium/bin/python -c "import selenium, pytest" >/dev/null 2>&1; then
                        PYTHON_BIN=/home/ubuntu/.venvs/selenium/bin/python
                    else
                        python3 -m venv .venv-selenium
                        .venv-selenium/bin/pip install -q --upgrade pip
                        .venv-selenium/bin/pip install -q selenium pytest
                        PYTHON_BIN=.venv-selenium/bin/python
                    fi
                    "$PYTHON_BIN" -m pytest tests/test_ui.py
                '''
            }
            post {
                failure {
                    archiveArtifacts artifacts: 'selenium_failure.png', allowEmptyArchive: true
                }
            }
        }
    }
}
