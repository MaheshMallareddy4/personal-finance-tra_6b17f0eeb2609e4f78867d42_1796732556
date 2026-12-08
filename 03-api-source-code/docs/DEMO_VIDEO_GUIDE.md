# Optional API demo video

This deliverable is optional and accepts a video-platform URL, not a video upload
or a document. No video has been recorded or published in this package.

Suggested 2-3 minute recording:

1. Show the running API `/health` and Swagger `/docs` on your actual deployment.
2. Register a fictional user, log in and use Swagger's Authorize button with the
   returned bearer token. Keep passwords/tokens out of a published recording.
3. Create categories such as Salary and Food. Add income `500.00` and expense
   `125.50` with the same month in `occurred_on`.
4. Show list/date filters and `/reports/summary`: balance `374.50`.
5. Update the expense to `130.00`; show balance `370.00`, then delete the records.
6. Show a rejected negative amount (422), logout (204), and rejected private request
   after logout (401). Briefly show the test report and the class hierarchy.

You can also run `scripts/smoke_demo.py` against the deployed URL and narrate the
HTTP statuses. Upload the recording to a supported video platform and paste its
viewable link into the Demo Video row. Confirm your evaluator has access.
