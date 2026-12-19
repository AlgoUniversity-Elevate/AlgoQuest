# Video transcripts

Each curriculum video can have a UTF-8 WebVTT file uploaded in Django admin.
The file is stored using Django's configured file storage under `transcripts/`.
Valid cues and the source VTT are cached on the video, along with plain text
for AI context and search. Invalid or empty uploads are rejected in the admin.
Changing a video source clears its previous transcript.

## Processing

Run the following from `backend/` after applying migrations.

```sh
python manage.py migrate
python manage.py process_video_transcripts
python manage.py process_video_transcripts --video-id 42 --retry
```

The command processes up to 100 pending videos per invocation. Use
`--limit` to change the batch size. Schedule it periodically in the deployment
environment to prepare new videos. It first requests English YouTube captions
through yt-dlp, then uses Groq Whisper when captions are unavailable. Uploaded
video files and other supported yt-dlp URLs can also be transcribed. The
command stores timed segments as WebVTT and plain text. Failed or unavailable
videos require `--retry` after the cause is resolved. In-progress claims expire
after one hour, and completed videos are skipped.

Whisper uses the existing server-side `GROQ_API_KEYS` comma-separated key pool
and `GROQ_BASE_URL`. Optional settings are `WHISPER_MODEL` (default
`whisper-large-v3-turbo`), `WHISPER_TIMEOUT_SECONDS` (default 120), and
`WHISPER_CONVERSION_TIMEOUT_SECONDS` (default 600).
Without keys, caption retrieval still works and videos requiring Whisper become
unavailable. Audio is sent to Groq for transcription. The implementation limits
uploads to 25 MiB per request. Larger files and unsupported formats are
converted into ten-minute MP3 segments using the system `ffmpeg` executable.
Remote downloads are limited to 1 GiB. Install ffmpeg on processing workers
when conversion is needed. Keys remain on the backend.

## Retrieval and search

`GET /api/curriculum/<cohort>/lesson/<id>/transcript` returns status, timed
entries in seconds, and VTT for an accessible published lesson. The player
shows a synchronized, seekable transcript and native caption track where
applicable. Pending transcripts are checked periodically while the lesson is
open. `GET /api/curriculum/<cohort>/search-index?q=<term>` retains the
existing index and adds one timed match per video. Use `all` for the
authenticated global index. Search links use `lessonId` and `t` in seconds.

## Tests

From `backend/`, install the test requirements and run
`pytest tests/test_video_transcripts.py` or
`python manage.py test tests.test_video_transcripts`.
From `frontend/`, run `npm test` and `npm run typecheck`.
