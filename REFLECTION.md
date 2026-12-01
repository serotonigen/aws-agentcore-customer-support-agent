My Project Reflection

Coming from a non-technical background in pharmacy, this project was particularly challenging for me. While I have some foundational knowledge of cloud computing and even AWS Certified Cloud Practitioner certification, bringing together multiple AWS services, editing Python code, managing dependencies and troubleshooting a cloud-deployed AI agent was an entirely different experience. It required considerable patience, persistence and a willingness to learn through repeated failures.

One important design decision was integrating the order tracking API and refund processing Lambda function through the Model Context Protocol (MCP). This allowed the agent to retrieve actual information and execute customer requests rather than rely solely on the language model's knowledge. I also implemented persistent memory to retain customer information and preferences across independent sessions.

Personally, the deployment process was  the most exhausting part of the project. I was dealing with outdated tooling, expired AWS credentials, network timeouts due to poor internet service, Windows-to-Linux dependency incompatibilities, OpenTelemetry failures and PowerShell formatting issues. At several points, resolving one error only led to another.

Test 6 involved browser integration and  was particularly challenging for me. The required AgentCoreBrowser implementation had been removed from a newer version of the Strands library. I had to downgrade the library,  encountered permission errors and subsequently a missing Linux system dependency. Through CloudWatch diagnostics, I implemented a workaround to restore the Node.js driver's execution permissions and pinned Playwright to the 1.58.0 version.

Due to the number of unsuccessful attempts I had, I was not  satisfied with a single successful browser test so i went beyond the rubric by repeating the Udacity test and subsequently requesting the page title and three visible headings from the AWS homepage too. This gave me some confidence in the reliability of my implementation.

From a production standpoint, I would prioritise dependency version control, automated integration testing, secure Gateway authentication, comprehensive observability and limits on unsuccessful tool retries to manage operational costs, moving forward.

Perhaps my greatest lesson from this was understanding that successful deployment does not necessarily translate to a functional application. Despite the frustration and time invested, this project gave me practical experience in troubleshooting, interpreting logs, adapting to technical limitations and understanding the relationship between different cloud services. These are skills I hope to build upon as I continue my transition into technology.
