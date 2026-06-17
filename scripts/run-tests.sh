#!/bin/sh

echo "Running frontend tests..."

cd frontend || exit 1
npm run test:coverage || exit 1

echo "Running backend tests..."

cd ../backend || exit 1

if [ -f "venv/bin/activate" ]; then
    . venv/bin/activate
fi

python3 manage.py test || exit 1

echo "✅ All tests passed"
