#!/bin/bash

# Voice AI intake demo — local dev setup script.
echo "🚀 Setting up the voice AI intake demo..."

echo "📋 Checking prerequisites..."

if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3.11+ is required but not installed."
    exit 1
fi

if ! command -v node &> /dev/null; then
    echo "❌ Node.js is required but not installed."
    exit 1
fi

if ! command -v docker &> /dev/null; then
    echo "⚠️  Docker not found — you can still run each service directly with"
    echo "   Poetry/npm, but docker-compose (the easiest path) needs it."
fi

if [ ! -f ".env" ]; then
    echo "📝 Creating .env from .env.example..."
    cp .env.example .env
    echo "✅ .env created. Edit it with your Deepgram / Azure OpenAI credentials"
    echo "   before running the agent — see README.md's setup section."
else
    echo "✅ .env already exists"
fi

if ! command -v poetry &> /dev/null; then
    echo "📦 Installing Poetry..."
    curl -sSL https://install.python-poetry.org | python3 -
    export PATH="$HOME/.local/bin:$PATH"
fi

echo "📦 Installing backend dependencies..."
(cd backend && poetry install)

echo "📦 Installing agent dependencies..."
(cd agent && poetry install)

echo "📦 Installing frontend dependencies..."
(cd frontend && npm install)

echo ""
echo "✅ Setup complete!"
echo ""
echo "📋 Next steps:"
echo "1. Edit .env with your Deepgram + Azure OpenAI credentials"
echo "   (the stack boots without them; the agent needs them to run a real call)"
echo "2. Run the whole stack:      docker compose up --build"
echo "   ...or run services individually — see README.md"
echo "3. No credentials yet? Try:  cd agent && poetry run python -m agent.text_harness"
echo "   to exercise the conversation design over plain text with just an"
echo "   Azure OpenAI key — no LiveKit/Deepgram/phone setup needed."
echo ""
echo "🔗 For full details, see README.md"
