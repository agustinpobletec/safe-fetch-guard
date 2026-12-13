# Safe Fetch Guard 0.1.0 demo

## Video script (45 seconds)

Prepare two empty folders and open the [README demo](../../README.md#install-and-try-010-in-under-10-minutes). Keep the terminal output visible. Cut installation waits in the recording.

| Time | Show | Say |
| --- | --- | --- |
| 0–6 s | Highlight the two URLs in the README. | “Both links use HTTPS. Which one points back to the server running your app?” |
| 6–18 s | Paste the Node.js block in the first folder. Highlight the final two lines. | “I installed Safe Fetch Guard from npm. The example domain passes local validation. The loopback address is blocked with the code ADDRESS.” |
| 18–31 s | Run the Python block in the second folder. Place both results side by side. | “Here’s version 0.1.0 from PyPI in a fresh virtual environment. Same inputs, same result.” |
| 31–45 s | Highlight the validator calls, then the guarded fetch names below the output. | “Neither validator contacted those URLs. When you actually fetch a link, use safeFetch in Node or safe_fetch in Python to check DNS answers and redirects too.” |

## Feedback

1. Which runtime and operating system did you use, and how long did it take to see both output lines?
2. Where did you hesitate or need to change a command, if anywhere?
3. After seeing the results, what would you use to fetch a user-supplied URL, and why?
