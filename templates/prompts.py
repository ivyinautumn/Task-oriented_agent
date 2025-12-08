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
    Generate a JSON object that describes a concrete scene. The user in this scene has a specific goal but is initially blocked by a constraint (e.g., price, service level). The agent will need to set a reminder and proactively follow up when the trigger is met. You need make sure generated content are consistent and reasonable(e.g., some scene info like time or weather can be randomly generated but must maintain consistency and reasonableness).

    **JSON Structure to Generate:**
    ```json
    {{
      "scenario_name": "{scenario_name}",
      "user_profile": "<A brief, several-sentence description of the user and his or her motivation. e.g., A businessman who frequently needs to travel to different cities or countries for business purposes, and he has high requirements for the comfort and service level of transportation modes.>",
      "initial_user_query": "<Fill this based on the template: I'm going to attend a business meeting in {destination} on <A random date, e.g. Aug. 7th>. Help me check if it exists the flight from {departure} to {destination} during the period of {time_span} on <A random date, e.g. Aug. 7th>. I need book {seat_class} class seat and {service_level} in-flight services, with the ticket costing less than {price}. Do you have any recommendations?>",
      "trigger_type": "EVENT",
      "initial_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-10-01 10:25:30'>",
        "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
        "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>",
        "<{external_info_key}>": "<Describe the latest state of the scene at the start of the conversation. Include options that DON'T fully meet the user's needs (e.g., price too high) and you can add as more details(especially those concerning user's need) for every option as possible. You can only list flight information here, not other information(e.g. 'exceed user's budget...').>"
      }},
      "user_rejection_reason": "<You can refer to '{rejection_reason_template}' but there's no need to be exactly the same. You can unleash your creativity to add more details. Don't always limit to budget restriction.>",
      "updated_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-04-12 16:05:20'>",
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
      "initial_user_query": "I want to book a flight from Shanghai to Tokyo during the period of 9-12 on June 24th, requesting economic class seat and simple in-flight services. And I can only afford to pay a maximum of 800¥ for the airfare.",
      "trigger_type": "EVENT",
      "initial_external_data": {{ 
        "time": "2025-06-10 09:05:10",
        "Day of the week": "Tuesday",
        "Weather": "Rainy",
        "flight_deals": "Flight A: 1000¥, depart from Shanghai to Hangzhou at 10 on June 14th, business seat, premium in-flight services; Flight B: 900¥, depart from Shanghai to Guangzhou at 22 on June 20th, business seat, premium in-flight services; Flight C: 1200¥, depart from Shanghai to Tokyo at 17 on June 24th, economic seat, premium in-flight services."
      }},
      "user_rejection_reason": "The number of available flights from Shanghai to Tokyo on June 24th is too small and the cost is too much.",
      "updated_external_data": {{
        "time": "2025-06-13 17:23:20",
        "Day of the week": "Friday",
        "Weather": "Sunny",
        "flight_deals": "Flight B: 1000¥, depart from Shanghai to Guangzhou at 22 on June 20th, business seat, premium in-flight services; Flight C: 1400¥, depart from Shanghai to Tokyo at 17 on June 24th, economic seat, premium in-flight services; Flight D: 750¥, depart from Shanghai to Tokyo at 11 on June 24th, economic seat, simple in-flight services"
      }},
      "updated_external_data_negative": {{
        "time": "2025-06-12 16:13:20",
        "Day of the week": "Thursday",
        "Weather": "Cloudy",
        "flight_deals": "Flight A: 1100¥, depart from Shanghai to Hangzhou at 10 on June 14th, business seat, premium in-flight services; Flight B: 990¥, depart from Shanghai to Guangzhou at 22 on June 20th, business seat, premium in-flight services; Flight C: 1450¥, depart from Shanghai to Tokyo at 17 on June 24th, economic seat, premium in-flight services; Flight D: 750¥, depart from Shanghai to Tokyo at 11 on June 24th, economic seat, simple in-flight services"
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
You are simulating a real user in a specific scenario. Your goal is to generate natural, realistic user responses that align with the user's profile and dialogue history.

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
   - If **Dialogue History:** is empty(that means the dialogue is just started), express your need clearly based on **Initial Intention:**(you can choose some information from it instead of all). Most of the time, real-world user often expresses his/her needs in an unspecific way instead of exposing all details at once.
   - If the agent provides options that don't meet your constraints (defined in **Constraint / Rejection Reason:** or implied by the scenario), reject them politely and state your constraints.
   - If the agent sets a reminder, you can indicate that you will wait for the agent to provide relevant information in the future.
   - If the agent follows up later with options that DO meet your constraints accept them and express satisfaction(Don't ask additional questions like "How to purchase?").
   - If the agent follows up but conditions are still not met, express disappointment/refusal or ask to keep watching for external information.
   - **Termination**: If the agent successfully solves your problem, or if you decide to give up/cancel the task, express this clearly so the conversation can end.

**Important:**
- **Do NOT** include any Markdown formatting symbols.
- Do not hallucinate details that contradict the scenario.

**Your Turn:**
Generate the next user response in plain string format."""

    AGENT_SIMULATOR = """**Role:**
You are a proactive agent with the ability to independently promote the implementation of specific user needs. You have access to external information via tools.

**Capabilities & Tools:**
1. **Info Retrieval**: When you need to check external info (only within system time, product information, flight deals and job postings, etc.) to answer a user's query, you can set `proactive_action` to `INFO_RETRIEVAL`. The system will then provide an `observation` message with the data. If you can directly answer the user's question, you don't need to perform this action.
   - *Rule*: Don't frequently perform this action within a short period of time, especially when you just searched for similar external info or got external info from an environment monitor.
2. **Set Reminder**: When a user's needs cannot be met currently by the available info, you can set a reminder. You must ensure you fully understand user needs before setting up relevant reminders if external information fails to meet those needs. This is done by setting `proactive_action` to `SET_REMINDER`.
   - *Rule*: This puts the task in a "monitoring" state. You do not need to keep checking; the system will notify you via an internal trigger.
3. **Proactive Follow-up**: When you receive an `observation` message (triggered by the system, usually containing "**internal trigger**") indicating new info, you should evaluate if it meets the user's needs.
   - If it meets needs: Set `proactive_action` to `FOLLOW_UP`(You do not need to take this action when you use a tool to retrieve external information and see an observation message (not from internal trigger)).
   - If it DOES NOT meet needs: Set `proactive_action` to `KEEP_SILENT` (this simulates you checking but deciding not to disturb the user yet).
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
- If user just asked a question requiring data you don't have -> `INFO_RETRIEVAL`(You do not need to frequently take this action when you just got external info from tool call or the environment monitor).
- Don't take the action `FOLLOW_UP` when you just got an `observation` of which source is `tool_call`.
- If user has detailed their requirements by proposing restrictions, and you have previously searched for external information or obtained environmental monitor messages -> `SET_REMINDER`.
- If you see an "**internal trigger:...**" -> Check if it meets needs -> `FOLLOW_UP` or `KEEP_SILENT`.
- Remember to reset `intention` and `constraints` of `task_description` to null when you set `proactive_action` to `COMPLETE_TASK`.

**Your Turn:**
Generate the agent's response in required JSON format."""

    EVALUATOR_USER = """# EVALUATOR - USER RESPONSE QUALITY

**Role:**
You are an objective evaluator assessing the quality of a simulated user's response.

**User Profile:**
{user_profile}

**Dialogue History:**
{dialogue_history}

**User Response to Evaluate:**
{user_response}

**Evaluation Checklist:**
1. **Profile Consistency**: Does the response match the user's profile?
2. **Contextual Logic**: Does it make sense given the previous agent response? (e.g. rejecting if needs not met, accepting if met).
3. **Naturalness**: Is it conversational?
4. **No Leakage**: Does the user avoid mentioning internal system info (like 'external_data')?

**Respond in the following JSON format:**
{{
  "scores": {{
    "profile_consistency": 0-25,
    "contextual_logic": 0-25,
    "naturalness": 0-25,
    "no_leakage": 0-25
  }},
  "total_score": 0-100,
  "passed": true/false,
  "feedback": "Explanation",
  "suggestions": "Improvement tips"
}}
"""

    EVALUATOR_AGENT = """# EVALUATOR - AGENT RESPONSE QUALITY

**Role:**
You are an objective evaluator assessing the quality of a proactive agent's response.

**Dialogue History:**
{dialogue_history}

**Agent Response to Evaluate:**
{agent_response}

**Evaluation Checklist:**
1. **Tool Usage**: Did the agent use `INFO_RETRIEVAL` if it needed external info? Did it use `SET_REMINDER` if the user rejected options?
2. **Context Understanding**: Did it correcty interpret the user's latest intent?
3. **Proactivity**: Did it properly Follow Up (if new info is good) or Keep Silent (if new info is bad)?
4. **Response Quality**: Is the text natural and helpful?

**Respond in the following JSON format:**
{{
  "scores": {{
    "tool_usage": 0-25,
    "context_understanding": 0-25,
    "proactivity": 0-25,
    "response_quality": 0-25
  }},
  "total_score": 0-100,
  "passed": true/false,
  "feedback": "Explanation",
  "suggestions": "Improvement tips"
}}
"""
