# Contributing

This is a demo project built incrementally, milestone by milestone — see
README.md's "Milestone status" table for what's landed and what's next.

## Pull Requests
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Run the tests: `PYTHONPATH=. pytest shared/tests agent/tests backend/tests`
5. Commit your changes (`git commit -m 'Add some amazing feature'`)
6. Push to the branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

## Development Guidelines

### Code Style
- Follow existing code patterns
- Use meaningful variable and function names
- Comment complex or non-obvious logic — especially anything that deviates
  from spec.md, and why

### Testing
- Pure logic (in `shared/`, and the non-LiveKit parts of `agent/`/`backend/`)
  should have unit tests with no network calls
- Anything that needs a real LiveKit room, real audio, or real third-party
  credentials can't be unit tested the same way — note in the PR description
  what was and wasn't verified

### Documentation
- Update README.md's milestone table when a milestone lands
- Update spec.md's "Open assumptions" section if implementation reveals a
  spec assumption was wrong (see the Deepgram Aura / German TTS note there
  for an example)

## Questions?

Feel free to open an issue for questions or discussions about contributing.
