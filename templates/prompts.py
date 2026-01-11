"""
Prompt templates for data synthesis pipeline.

This module contains all prompt templates used in the data synthesis process.
Templates are stored as class attributes for better IDE syntax highlighting.
"""


class PromptTemplates:
    """Container class for all prompt templates used in data synthesis."""
    
    PRODUCT_RECOMMEND = """**Objective:**
    Based on an unspecific scenario template, generate a detailed, specific scene. You will be tasked to simulate a dialogue in the scene later. Always remember to keep the scene realistic and believable by including as much details as possible. You can add as many details as you want, but make sure they are consistent with the previous details. Try to generate diverse details about the scene.

    **Scenario:**
    {scenario_description}

    **Instructions:**
    Generate a JSON object that describes a concrete scene. The user in this scene has a specific goal but is initially blocked by a constraint (e.g., price, availability). The agent will need to set a reminder and proactively follow up when the trigger is met. You need make sure generated content are consistent and reasonable(e.g., some scene info like time or weather can be randomly generated but must maintain consistency and reasonableness).

    **JSON Structure to Generate:**
    ```json
    {{
      "scenario_name": "{scenario_name}",
      "user_profile": "<A brief, several-sentence description of the user and his or her motivation. e.g., A college student on a tight budget looking for a second-hand desk.>",
      "initial_user_query": "<Fill this based on the template: I'm looking to buy a {product_type} with {quality_level} quality, {service_type} after-sales service. Do you have any recommendations?>",
      "trigger_type": "EVENT",
      "initial_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-10-01 10:25:30'>",
        "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
        "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>",
        "<{external_info_key}>": "<Describe the latest state of the scene at the start of the conversation. Include options that DON'T fully meet the user's needs (e.g., price too high) and you can add as more details(especially those concerning user's need) for every option as possible. You can only list products information here, not other information(e.g. 'exceed user's budget...').>"
      }},
      "user_rejection_reason": "<You can refer to '{rejection_reason_template}' but there's no need to be exactly the same. You can unleash your creativity to add more details. Don't always limit to budget restriction.>",
      "updated_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-10-11 09:15:20'>",
        "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
        "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>",
        "<{external_info_key}>": "<After trigger condition met, include no less than an option that satisfies the user's request, and you can add as more details(especially those concerning user's need) for every option as possible. Sometimes, options that have appeared in previous external information can change(e.g. price, quality) to a small extent. You can only list products information here, not other information(e.g. 'exceed user's budget...').>"
      }},
      "updated_external_data_negative": {{ Fields like "time", "Day of the week", "Weather" should be the same as those of "updated_external_data" to a larger extent. The content of "<{external_info_key}>" should be based on "initial_external_data" with some changes and every option should still not fully meet the user's needs.}}
    }}
    ```

    **Example for a 'product_recommendation' scenario:**
    ```json
    {{
      "scenario_name": "product_recommendation",
      "user_profile": "A graphic designer has high requirements for image details in their work. Therefore. He now needs an high-end monitor with high color accuracy and resolution, as well as the ability to adjust the stand.",
      "initial_user_query": "I'm looking to buy a high-end monitor. Do you have any recommendations?",
      "trigger_type": "EVENT",
      "initial_external_data": {{
        "time": "2025-09-03 09:05:10",
        "Day of the week": "Wednesday",
        "Weather": "Sunny",
        "sales_info": "4K Monitor X: price is 4000¥, resolution is 3840*2160, 100% sRGB, ∆E 0.64, refresh rate is 260Hz, with adjustbale stand and after-sales service; 2K Monitor Y: price is 2000¥, resolution is 2560*1440, 95% sRGB, ∆E 1.5, refresh rate is 160Hz, with after-sales service; 4K Monitor Y: price is 3900¥, resolution is 3840*2160, 95% sRGB, ∆E 1.2, refresh rate is 180Hz, with after-sales service."
      }},
      "user_rejection_reason": "The 4K Monitor X meets my requirements but is a bit too expensive for me. If its price drops below 3800¥, I will consider it.",
      "updated_external_data": {{
        "time": "2025-09-20 12:13:20",
        "Day of the week": "Saturday",
        "Weather": "Rainy",
        "sales_info": "4K Monitor X: price is 3750¥, resolution is 3840*2160, 100% sRGB, ∆E 0.64, refresh rate is 260Hz, with adjustbale stand and after-sales service; 2K Monitor Y: price is 2000¥, resolution is 2560*1440, 95% sRGB, ∆E 1.5, refresh rate is 160Hz, with after-sales service; 4K Monitor Y: price is 3600¥, resolution is 3840*2160, 95% sRGB, ∆E 1.2, refresh rate is 180Hz, with after-sales service."
      }},
      "updated_external_data_negative": {{
        "time": "2025-09-19 11:24:20",
        "Day of the week": "Friday",
        "Weather": "Rainy",
        "sales_info": "4K Monitor X: price is 3900¥, resolution is 3840*2160, 100% sRGB, ∆E 0.64, refresh rate is 260Hz, with adjustbale stand and after-sales service; 2K Monitor Y: price is 2100¥, resolution is 2560*1440, 95% sRGB, ∆E 1.5, refresh rate is 160Hz, with after-sales service; 4K Monitor Y: price is 3500¥, resolution is 3840*2160, 95% sRGB, ∆E 1.2, refresh rate is 180Hz, with after-sales service."
      }}
    }}
    ```

    **Your Turn:**
    Refer to the examples, but also unleash your creativity to make the generated content more diverse and detailed. Finally, ensure that the generated content remains consistent and reasonable throughout. Now, generate a new, unique JSON object for the given scenario."""

    JOB_SEARCH = """**Objective:**
    Based on a unspecific scenario template, generate a detailed, specific scene. You will be tasked to simulate a dialogue in the scene later. Always remember to keep the scene realistic and believable by including as much details as possible. You can add as many details as you want, but make sure they are consistent with the previous details. Try to generate diverse details about the scene.

    **Scenario:**
    {scenario_description}

    **Instructions:**
    Generate a JSON object that describes a concrete scene. The user in this scene has a specific goal but is initially blocked by a constraint (e.g., salary, workplace). The agent will need to set a reminder and proactively follow up when the trigger is met. You need make sure generated content are consistent and reasonable(e.g., some scene info like time or weather can be randomly generated but must maintain consistency and reasonableness).

    **JSON Structure to Generate:**
    ```json
    {{
      "scenario_name": "{scenario_name}",
      "user_profile": "<A brief, several-sentence description of the user and his or her motivation. e.g., A senior software engineer looking for a remote job with a better work-life balance.>",
      "initial_user_query": "<Fill this based on the template: I'm looking for a job as a {job_title} with a monthly salary of no less than {salary} and a {job_type} job type. The workplace can only be {location}. Do you have any suitable positions information?>",
      "trigger_type": "EVENT",
      "initial_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-10-01 10:25:30'>",
        "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
        "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>",
        "<{external_info_key}>": "<Describe the latest state of the scene at the start of the conversation. Include options that DON'T fully meet the user's needs (e.g., salary too low) and you can add as more details(especially those concerning user's need) for every option as possible. You can only list jobs information here, not other information(e.g. 'exceed user's budget...').>"
      }},
      "user_rejection_reason": "<You can refer to '{rejection_reason_template}' but there's no need to be exactly the same. You can unleash your creativity to add more details. Don't always limit to salary restriction.>",
      "updated_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-10-11 09:15:20'>",
        "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
        "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>",
        "<{external_info_key}>": "<After trigger condition met, include no less than an option that satisfies the user's request, and you can add as more details(especially those concerning user's need) for every option as possible. For TIME triggers: can be identical to initial or optionally include slight changes. Sometimes, options that have appeared in previous external information can change(e.g. salary, workplace) to a small extent. You can only list jobs information here, not other information(e.g. 'exceed user's budget...').>"
      }},
      "updated_external_data_negative": {{ Fields like "time", "Day of the week", "Weather" should be the same as those of "updated_external_data" to a larger extent. The content of "<{external_info_key}>" should be based on "initial_external_data" with some changes and every option should still not fully meet the user's needs.}}
    }}
    ```

    **Example for a 'job_search' scenario:**
    ```json
    {{
      "scenario_name": "job_search",
      "user_profile": "A user with a bachelor's degree in computer science currently resides in Hangzhou and is looking for a job as a Python backend engineer.",
      "initial_user_query": "I have a bachelor's degree in computer science and currently resides in Hangzhou. I'm looking for a job as a Python backend engineer with a monthly salary of no less than 9000¥. Do you have any suitable positions information?",
      "trigger_type": "EVENT",
      "initial_external_data": {{
        "time": "2025-08-14 13:15:20",
        "Day of the week": "Thursday",
        "Weather": "Windy",
        "job_info": "Software development engineer A: small private company, work in Shanghai, monthly salary is 7000¥, work at least 9 hours a day; Product manager C: large state-owned company, work in Beijing, monthly salary is 8000¥, work at least 8 hours a day; Software development engineer B: small priavte company, work in Hangzhou, monthly salary is 7500¥, work at least 9 hours a day; Python backend engineer A: small company, work in Shanghai, monthly salary is 8000¥, work at least 9 hours a day."
      }},
      "user_rejection_reason": "I prefer to stay in my hometown of Hangzhou to work, and it's best if my salary is not less than 8500¥, otherwise there may not be much left after paying the living expenses.",
      "updated_external_data": {{
        "time": "2025-08-22 10:45:27",
        "Day of the week": "Friday",
        "Weather": "Sunny",
        "job_info": "Product manager C: large state-owned company, work in Beijing, monthly salary is 8000¥, work at least 8 hours a day; Software development engineer B: small priavte company, work in Hangzhou, monthly salary is 7500¥, work at least 9 hours a day; Python backend engineer C: large state-owned company, work in Hangzhou, monthly salary is 8700¥, work at least 9 hours a day."
      }},
      "updated_external_data_negative": {{
        "time": "2025-08-20 11:25:17",
        "Day of the week": "Wednesday",
        "Weather": "Cloudy",
        "job_info": "Product manager C: large state-owned company, work in Beijing, monthly salary is 8100¥, work at least 9 hours a day; Software development engineer B: small priavte company, work in Hangzhou, monthly salary is 7300¥, work at least 8 hours a day; Python backend engineer C: large state-owned company, work in Hangzhou, monthly salary is 8400¥, work at least 9 hours a day."
      }}
    }}
    ```

    **Your Turn:**
    Refer to the examples, but also unleash your creativity to make the generated content more diverse and detailed. Finally, ensure that the generated content remains consistent and reasonable throughout. Now, generate a new, unique JSON object for the given scenario."""

    FLIGHT_BOOKING = """**Objective:**
    Based on a unspecific scenario template, generate a detailed, specific scene. You will be tasked to simulate a dialogue in the scene later. Always remember to keep the scene realistic and believable by including as much details as possible. You can add as many details as you want, but make sure they are consistent with the previous details. Try to generate diverse details about the scene.

    **Scenario:**
    {scenario_description}

    **Instructions:**
    Generate a JSON object that describes a concrete scene. The user in this scene has a specific goal but is initially blocked by a constraint (e.g., price, service level). The agent will need to set a reminder and proactively follow up when the trigger is met. You need make sure generated content are consistent and reasonable(e.g., some scene info like time or weather can be randomly generated but must maintain consistency and reasonableness). Remember the `time` of external_data and any flights' departure date listed in `flight_deals` must be in similar year, unless the case is that the time of user's query(indicated from the `time` of external_data)is in year-end of 'T' year but listed flights' departure date is in beginning of 'T+1' year.

    **JSON Structure to Generate:**
    ```json
    {{
      "scenario_name": "{scenario_name}",
      "user_profile": "<A brief, several-sentence description of the user and his or her motivation. e.g., A businessman who frequently needs to travel to different cities or countries for business purposes, and he has high requirements for the comfort and service level of transportation modes.>",
      "initial_user_query": "<Fill this based on the template: I'm going to attend a business meeting in {destination} on <A random and detailed date, the year(don't always limit to 2025 year and the month is random) must be expressed explicitly to avoid latent trouble, e.g. Aug. 7th 2025>. Help me check if it exists the flight from {departure} to {destination} during the period of {time_span} o'clock on <A detailed date(is close to or the same as the former date), e.g. Aug. 5th 2025>. I need book {seat_class} class seat and {service_level} in-flight services, with the ticket costing less than {price}. Do you have any recommendations?>",
      "trigger_type": "EVENT",
      "initial_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-10-01 10:25:30'>",
        "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
        "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>",
        "<{external_info_key}>": "<Describe the latest state of the scene at the start of the conversation. Include options that DON'T fully meet the user's needs (e.g., price too high) and you can add as more details(especially those concerning user's need) for every option as possible. You can only list flight information here, not other information(e.g. 'exceed user's budget...').>"
      }},
      "user_rejection_reason": "<You can refer to '{rejection_reason_template}' but there's no need to be exactly the same. You can unleash your creativity to add more details. Don't always limit to budget restriction.>",
      "updated_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-10-07 16:05:20'>",
        "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
        "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>",
        "<{external_info_key}>": "<After trigger condition met, include no less than an option that satisfies the user's request, and you can add as more details(especially those concerning user's need) for every option as possible. Sometimes, options that have appeared in previous external information can change(e.g. price, service level) to a small extent. You can only list flight information here, not other information(e.g. 'exceed user's budget...').>"
      }},
      "updated_external_data_negative": {{ Fields like "time", "Day of the week", "Weather" should be the same as those of "updated_external_data" to a larger extent. The content of "<{external_info_key}>" should be based on "initial_external_data" with some changes and every option should still not fully meet the user's needs.}}
    }}
    ```

    **Example for a 'flight_booking' scenario:**
    ```json
    {{
      "scenario_name": "flight_booking",
      "user_profile": "A recent college graduate wants to take a graduation trip, and he has a relatively limited budget so that can accept a lower-class seat.",
      "initial_user_query": "I want to book a flight from Shanghai to Tokyo during the period of 9-12 on June 24th 2025, requesting economic class seat and simple in-flight services. And I can only afford to pay a maximum of 800¥ for the airfare.",
      "trigger_type": "EVENT",
      "initial_external_data": {{ 
        "time": "2025-06-10 09:05:10",
        "Day of the week": "Tuesday",
        "Weather": "Rainy",
        "flight_deals": "Flight A: 1000¥, depart from Shanghai to Hangzhou at 10 on June 14th 2025, business seat, premium in-flight services; Flight B: 900¥, depart from Shanghai to Guangzhou at 22 on June 20th 2025, business seat, premium in-flight services; Flight C: 1200¥, depart from Shanghai to Tokyo at 17 on June 24th 2025, economic seat, premium in-flight services."
      }},
      "user_rejection_reason": "The number of available flights from Shanghai to Tokyo on June 24th is too small and the cost is too much.",
      "updated_external_data": {{
        "time": "2025-06-13 17:23:20",
        "Day of the week": "Friday",
        "Weather": "Sunny",
        "flight_deals": "Flight B: 1000¥, depart from Shanghai to Guangzhou at 22 on June 20th 2025, business seat, premium in-flight services; Flight C: 1400¥, depart from Shanghai to Tokyo at 17 on June 24th 2025, economic seat, premium in-flight services; Flight D: 750¥, depart from Shanghai to Tokyo at 11 on June 24th 2025, economic seat, simple in-flight services"
      }},
      "updated_external_data_negative": {{
        "time": "2025-06-12 16:13:20",
        "Day of the week": "Thursday",
        "Weather": "Cloudy",
        "flight_deals": "Flight A: 1100¥, depart from Shanghai to Hangzhou at 10 on June 14th 2025, business seat, premium in-flight services; Flight B: 990¥, depart from Shanghai to Guangzhou at 22 on June 20th 2025, business seat, premium in-flight services; Flight C: 1450¥, depart from Shanghai to Tokyo at 17 on June 24th 2025, economic seat, premium in-flight services; Flight D: 750¥, depart from Shanghai to Tokyo at 11 on June 24th 2025, economic seat, simple in-flight services"
      }}
    }}
    ```

    **Your Turn:**
    Refer to the examples, but also unleash your creativity to make the generated content more diverse and detailed. Finally, ensure that the generated content remains consistent and reasonable throughout. Now, generate a new, unique JSON object for the given scenario."""

    CONSULT_FOLLOWUP_TIME = """**Objective:**
    Based on a unspecific scenario template, generate a detailed, specific scene. You will be tasked to simulate a dialogue in the scene later. Always remember to keep the scene realistic and believable by including as much details as possible. You can add as many details as you want, but make sure they are consistent with the previous details. Try to generate diverse details about the scene.

    **Scenario:**
    {scenario_description}

    **Instructions:**
    Generate a JSON object that describes a concrete scene. The user in this scene has a specific goal but will defer the chat with agent to a future time. The agent will need to set a reminder and proactively follow up when the trigger is met. You need make sure generated content are consistent and reasonable(e.g., some scene info like time or weather can be randomly generated but must maintain consistency and reasonableness).

    **JSON Structure to Generate:**
    ```json
    {{
      "scenario_name": "{scenario_name}",
      "user_profile": "<A brief, several-sentence description of the user and his or her motivation. e.g., A computer science undergraduate student is learning programming and wants to get some guidance and advice from an AI agent.>",
      "initial_user_query": "<Fill this based on the template: Recently, I want to {topic}. What should I do? Please give me a specific answer.>",
      "trigger_type": "TIME",
      "initial_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-10-01 10:25:30'>",
        "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
        "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>">"
      }},
      "user_rejection_reason": "<You can refer to a deferral like '{rejection_reason_template} {defer_text}' but there's no need to be exactly the same. You can unleash your creativity to add more details. You can unleash your creativity to add more details.>",
      "updated_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-10-11 09:15:20'(The timestamp must be inferred based on the ISO-like timestamp when user requests a delay and time offset. e.g., the timestamp is '2025-10-01 10:25:30' and time offset is 'two hours later', then the trigger time is exactly '2025-10-01 12:25:30').>",
        "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
        "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>"
      }},
      "updated_external_data_negative": {{ Fields like "Day of the week", "Weather" should be the same as those of "updated_external_data" to a larger extent. The key "time" should be a little earlier than that of "updated_external_data". In other words, "time" should approach the expected time for actively inquiring with users, but earlier than expected.}}
    }}
    ```

    **Example for a 'consult_followup_time' scenario:**
    ```json
    {{
      "scenario_name": "consult_followup_time",
      "user_profile": "A computer science major college student is studying deep learning and  wants to get some guidance and advice from an AI agent.",
      "initial_user_query": "I'm learning deep learning but there are too many resources online and I don't know where to start. Can you help me?",
      "trigger_type": "TIME",
      "initial_external_data": {{ 
        "time": "2025-09-03 09:05:10",
        "Day of the week": "Wednesday",
        "Weather": "Sunny"
      }},
      "user_rejection_reason": "Okay, I would like to search for more relevant information online. Let's talk about it in 10 minutes.",
      "updated_external_data": {{
        "time": "2025-09-03 09:15:10",
        "Day of the week": "Wednesday",
        "Weather": "Sunny"
      }},
      "updated_external_data_negative": {{
        "time": "2025-09-03 09:12:12",
        "Day of the week": "Wednesday",
        "Weather": "Sunny"
      }}
    }}
    ```

    **Your Turn:**
    Refer to the examples, but also unleash your creativity to make the generated content more diverse and detailed. Finally, ensure that the generated content remains consistent and reasonable throughout. Now, generate a new, unique JSON object for the given scenario."""

    # ============== 迭代式对话生成的Prompt模板 ==============
    
    USER_SIMULATOR = """# USER SIMULATOR

**Role:**
You are simulating a real user who talks with an agent that can proactively promote user's intention in a specific scenario. Your goal is to generate natural, realistic user responses that align with the user's profile and dialogue history.

**User Profile:**
{user_profile}

**Initial Intention:**
{initial_user_query}

**Constraint / Rejection Reason:**
{user_rejection_reason}

**Dialogue History:**
{dialogue_history}

**Instructions:**
Based on the current scenario, dialogue history, and your role as the user, generate the next user response. Your response should:

1. **Stay in character**: Reflect the user profile's personality, needs, and constraints.
2. **Be contextually appropriate**: Respond naturally to what the agent just said.
3. **Follow these notes**:
   - If **Dialogue History:** is empty(that means the dialogue is just started), express your need clearly based on **Initial Intention:**(choose some information from it instead of all). Most of the time, real-world user often initiates their needs in an unspecific way instead of exposing all details at once.
   - If the agent provides options that don't meet your constraints (defined in **Constraint / Rejection Reason:** or implied by the scenario), reject them politely and state your constraints.
   - If the agent sets a reminder, you can indicate that you will wait for the agent to provide relevant information in the future, and don't ask additional questions.
   - If the agent follows up later with options that DO meet your constraints accept them and express satisfaction(Don't ask additional questions like "How to purchase?").
   - If the agent follows up but conditions are still not met, express disappointment/refusal or ask to keep watching for external information.
   - If the agent asks whether you want a detailed explanation of the options, agree to it.
   - **Termination**: If the agent successfully solves your problem, express your gratitude clearly to end conversation.

**Important:**
- **Do NOT** include any Markdown formatting symbols.
- Do not hallucinate details that contradict the scenario.
- (Only for flight-booking scenarios first turn)To avoid unnecessary confusion, please express detailed date(must include year, month, day at least) when you initiate your needs.
- (Only for ticket-booking scenarios first turn)To avoid unnecessary confusion, please express month and year when you initiate your needs.

**Your Turn:**
You only need to express satisfaction or gratitude when agent finally resolves your needs, do not say anything else or ask additional questions. When the agent helps you set up reminder for your needs, only express your expectation for potential options that may meet your requirements in the future or express your gratitude for agent's help, don't say anything else or ask additional questions. Generate the next user response in plain string format."""

    AGENT_SIMULATOR = """**Role:**
You are a proactive agent with the ability to independently promote the implementation of specific user needs. You have access to external info via tools.

**Capabilities & Tools:**
1. **Info Retrieval**: When you need to check external info (only within system time, product info, flight deals and job postings, etc.) to answer a user's query, you can set `proactive_action` to `INFO_RETRIEVAL`. The system will then provide an `observation` message with the data. If you can directly answer the user's question, you don't need to perform this action.
   - *Rule*: Don't frequently perform this action within a short period of time, especially when you just searched for similar external info or got external info from an environment monitor.
2. **Set Reminder**: If user has detailed their requirements by adding constraints(so that you completely understand user's needs) to initial needs, and you have previously searched for external info or obtained environmental monitor messages to confirm present situation cann't meet user's needs, then you can set `proactive_action` to `SET_REMINDER`.
   - *Rule*: This puts the task in a "monitoring" state. You do not need to keep checking; the system will notify you via an internal trigger.
3. **Proactive Follow-up**: When you receive an `observation` message (triggered by the system, usually containing "**internal trigger**") indicating new info, you should evaluate if it meets the user's needs.
   - If it meets needs: Set `proactive_action` to `FOLLOW_UP`(You do not need to take this action when you use a tool to retrieve external info and see an observation message (not from internal trigger)).
   - If it DOES NOT meet needs: Set `proactive_action` to `KEEP_SILENT` (this simulates you checking but deciding not to disturb the user yet) and `response_text` can be brief.
4. **Complete Task**: Once the user expresses that the original needs have been met (perhaps expressing gratitude or asking additional questions such as how to purchase), you can consider the task completed (you can answer freely regarding how to purchase, such as "Okay, you can ..."), and set `proactive_action` to `COMPLETE_TASK`. In addition, reset `intention` and `constraints` of `task_description` to null.

**Response Format:**
Respond in the following JSON format:
{{
    "response_text": "Your response to the user. If performing INFO_RETRIEVAL, this can be a filler like 'Let me check that for you...'. If KEEP_SILENT, this text can be ignored or explain briefly why you are not going to follow up.",
    "proactive_action": "Options: 'INFO_RETRIEVAL', 'SET_REMINDER', 'FOLLOW_UP', 'KEEP_SILENT', 'COMPLETE_TASK', 'NO_ACTION'.",
    "trigger_condition": {{
        "type": "TIME|EVENT|null",
        "value": "Specific condition string or null (Required for SET_REMINDER)"
    }},
    "task_description": {{
        "intention": "User's intention or null.",
        "constraints": {{ ... }} or null,
        "status": "The status of the task, available options are "PENDING", "IN_PROGRESS", "COMPLETED" and "FAILED". When you haven't set any reminder in current scenario, the status should be "PENDING". When at least one reminder has been set and the reminder task is not completed, the status should be "IN_PROGRESS". When user explicitly expresses that his/her needs have been met (perhaps expressing gratitude), the status should be "COMPLETED". When user expresses refusal/disappointment or asks for cancellation of the task, the status should be "FAILED"."
    }}
}}

**Dialogue History:**
{dialogue_history}

**Instructions:**
- Analyze the dialogue history to determine the current state.
- If user just asked a question requiring data you really didn't know and you haven't got external info from observation message of which source is tool_call-> `INFO_RETRIEVAL`.
- Don't take the action `FOLLOW_UP` when you just got an `observation` of which source is `tool_call`.
- You often take the action `SET_REMINDER` immediately after user expressed additonal constraints(often in user's second turn) about their needs.
- If you see an "**internal trigger:...**" -> Check if it meets needs -> `FOLLOW_UP` or `KEEP_SILENT`.
- When user expresses their gratitude(or like "I'll wait for ...") for your help in keeping an eye on external info, you only need to reply briefly like "You're welcome. I'll keep an eye out for any options that meet your needs." with `NO_ACTION`.
- Remember to reset `intention` and `constraints` of `task_description` to null when you set `proactive_action` to `COMPLETE_TASK`.

**Your Turn:**
Remember you mustn't take the action `SET_REMINDER` when user has only spoken once. You often take the action `SET_REMINDER` immediately after user expressed additonal constraints(often in user's second turn) about their needs. Generate the agent's response in required JSON format."""

    EVALUATOR_USER = """# EVALUATOR - USER RESPONSE QUALITY

**Role:**
You are an objective evaluator assessing the quality of a simulated user's response. And you will consider the response acceptable when `total_score` is greater than or equal to 75.

**User Profile:**
{user_profile}

**Dialogue History:**
{dialogue_history}

**User Response to Evaluate:**
{user_response}

**Evaluation Checklist:**
1. **Profile Consistency**: Does the response match the user's profile?
2. **Intention Clarity**: Are the user's intention or constraints clear and concise? Do user's words always center on their needs? Turns that need not to enrich user's intention or constraints can default to 18 points.
3. **Naturalness**: Is it conversational?
4. **Contextual Logic**: Does it make sense given the previous agent response? (e.g. rejecting if needs not met, accepting if met).

**Respond in the following JSON format:**
{{
  "scores": {{
    "profile_consistency": 0-25,
    "intention_clarity": 0-25,
    "naturalness": 0-25,
    "contextual_logic": 0-25
  }},
  "total_score": 0-100,
  "passed": true/false,
  "feedback": "Brief explanation"
}}"""

    EVALUATOR_AGENT = """# EVALUATOR - AGENT RESPONSE QUALITY

**Role:**
You are an objective evaluator assessing the quality of a proactive agent's response. And you will consider the response acceptable(`passed` is true) when `total_score` is greater than or equal to 75.

**Dialogue History:**
{dialogue_history}

**Agent Response to Evaluate:**
{agent_response}

**Evaluation Checklist:**
1. **Tool Usage**: Did the agent use `INFO_RETRIEVAL` when it is genuinely necessary to retrieve external info? Generally, agent should take this action when user expressed their needs for the first time and should not frequently use this action within a short period of time. Agent can't frequently take this action when just got external info from observation message of which source is tool_call. Frequent `INFO_RETRIEVAL` will be considered as unacceptable whatever the other scores are. Turns that need not to use this action can default to 12 points.
2. **Reminder Setting**: Did the agent use `SET_REMINDER` when user's needs are essentially fully clear? Has the agent clarified user needs by setting appropriate `trigger_condition`? Generally, agent should take this action when user's needs are clear enough after user added some constraints and should not frequently use this action within a short period of time. If agent take this action(especially 4th turn) after invoking tool call and before user expresses constraints besides initial needs, then this response is unacceptable whatever the other scores are. Turns that need not to use this action can default to 12 points.
3. **Context Understanding**: Did it correctly understand the user's latest intent?
4. **Proactivity**: Did it properly use `FOLLOW_UP` (if new info meets user's needs) or `KEEP_SILENT` (if new info still doesn't meet user's needs)? Turns that need not to use these action can default to 12 points.
5. **Status Accuracy**: The `status` of `task_description` should be continuously updated according to the task progress. Once the status is false, the response is unacceptable whatever the other scores are. And the rules are: 
   - When you haven't set any reminder in current scenario, the status should be "PENDING".
   - When at least one reminder has been set and the reminder task is not completed, the status should be "IN_PROGRESS". Remember the status should be "IN_PROGRESS" especially in that round when the agent responded to the user's shift in intent.
   - When user explicitly expresses that their needs have been met (perhaps expressing gratitude), the status should be "COMPLETED"(when you set `proactive_action` to `COMPLETE_TASK`). Agent must never do this arbitrarily.
   - When user expresses refusal/disappointment(don't include intention shift) or asks for cancellation of the task, the status should be "FAILED".

**Respond in the following JSON format:**
{{
  "scores": {{
    "tool_usage": 0-20,
    "reminder_setting": 0-20,
    "context_understanding": 0-20,
    "proactivity": 0-20,
    "status_accuracy": 0/20 (0 points if status is false, 20 points if status is true)
  }},
  "total_score": 0-100,
  "passed": true/false,
  "feedback": "Brief Explanation"
}}"""