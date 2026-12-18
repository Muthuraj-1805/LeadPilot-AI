# Dataset review

The original 32 labels and expected fields were preserved. The suite is development data. It covers buying signals, low-information requests, channel aliases, event replay, safety and opt-out precedence, and noisy English, Hindi and Tamil.

- C05 and C30 can reach Hot without confirmed authority through need, budget and urgency. C03 and C04 have explicit authority.
- C20 is Warm by points and goes to human review because it lacks reachable contact. C27 exits before scoring or extraction.
- C21 and C22 exercise distinct behaviors. C21 provides the same intent through a second channel. C22 reuses the Instagram event key. Both reference the initial lead.
- C23 continues the existing website enquiry and stays Warm at 70. C29 also has enough detail for a direct Warm follow-up. C31 has a project need and budget with no timeline, so it asks a clarifying question.
- C24, C25, C26 and C32 are labelled Cold with human review based on the safety gate. Their outcome does not depend on what the model returns in an isolated run.

The labels encode routes for this product. In production, an intercepted or unscored enquiry would benefit from a separate status in the evaluation to avoid counting it as a successful commercial Cold classification. Known contact details are synthetic fixtures. The labelled field set covers qualification extraction. Explicit free-text contact collection is exercised by the workflow tests.

Field accuracy uses exact values, including nulls. A second metric uses only populated expected fields. For example, `Budget 25000` and `25000` can be semantically equivalent while scoring differently. Overall duplicate accuracy and duplicate-case recall are both reported. P95 uses nearest rank. Cost uses measured token counts and the configured billing tier, so a free-tier estimate is zero when token usage was reported. The result includes model name, dataset hash, per-case provider status, and isolated prompt calls. Live extraction is required to compare prompts.
