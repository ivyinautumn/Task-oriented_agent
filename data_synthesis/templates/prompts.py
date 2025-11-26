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
      "trigger_type": "<EVENT>",
      "initial_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-10-01 10:25:30'>",
        "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
        "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>",
        "<{external_info_key}>": "<Describe the latest state of the scene at the start of the conversation. Include options that DON'T fully meet the user's needs (e.g., price too high) and you can add as more details(especially those concerning user's need) for every option as possible. You can only list products information here, not other information.>"
      }},
      "user_rejection_reason": "<You can refer to '{rejection_reason_template}' but there's no need to be exactly the same. You can unleash your creativity to add more details.>",
      "trigger_condition": "<You can refer to '{trigger_template}' but there's no need to be exactly the same. You can unleash your creativity to add more details.>",
      "updated_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-10-11 09:15:20'>",
        "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
        "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>",
        "<{external_info_key}>": "<After trigger condition met, include no less than an option that satisfies the user's request, and you can add as more details(especially those concerning user's need) for every option as possible. Sometimes, options that have appeared in previous external information can change(e.g. price, quality) to a small extent. You can only list products information here, not other information.>"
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
      "initial_external_data": {{
        "time": "2025-09-03 09:05:10",
        "Day of the week": "Wednesday",
        "Weather": "Sunny",
        "sales_info": "4K Monitor X: price is 4000¥, resolution is 3840*2160, 100% sRGB, ∆E 0.64, refresh rate is 260Hz, with adjustbale stand and after-sales service; 2K Monitor Y: price is 2000¥, resolution is 2560*1440, 95% sRGB, ∆E 1.5, refresh rate is 160Hz, with after-sales service; 4K Monitor Y: price is 3900¥, resolution is 3840*2160, 95% sRGB, ∆E 1.2, refresh rate is 180Hz, with after-sales service."
      }},
      "user_rejection_reason": "The 4K Monitor X meets my requirements but is a bit too expensive for me. If its price drops below 3800¥, I will consider it.",
      "trigger_condition": "The price of the monitor of which configuration is similar to 4K Monitor X drops below 3800¥.",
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
      "trigger_type": "<EVENT>",
      "initial_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-10-01 10:25:30'>",
        "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
        "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>",
        "<{external_info_key}>": "<Describe the latest state of the scene at the start of the conversation. Include options that DON'T fully meet the user's needs (e.g., salary too low) and you can add as more details(especially those concerning user's need) for every option as possible. You can only list jobs information here, not other information.>"
      }},
      "user_rejection_reason": "<You can refer to '{rejection_reason_template}' but there's no need to be exactly the same. You can unleash your creativity to add more details.>",
      "trigger_condition": "<You can refer to '{trigger_template}' but there's no need to be exactly the same. You can unleash your creativity to add more details.>",
      "updated_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-10-11 09:15:20'>",
        "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
        "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>",
        "<{external_info_key}>": "<After trigger condition met, include no less than an option that satisfies the user's request, and you can add as more details(especially those concerning user's need) for every option as possible. For TIME triggers: can be identical to initial or optionally include slight changes. Sometimes, options that have appeared in previous external information can change(e.g. salary, workplace) to a small extent. You can only list jobs information here, not other information.>"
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
      "initial_external_data": {{
        "time": "2025-08-14 13:15:20",
        "Day of the week": "Thursday",
        "Weather": "Windy",
        "job_info": "Software development engineer A: small private company, work in Shanghai, monthly salary is 7000¥, work at least 9 hours a day; Product manager C: large state-owned company, work in Beijing, monthly salary is 8000¥, work at least 8 hours a day; Software development engineer B: small priavte company, work in Hangzhou, monthly salary is 7500¥, work at least 9 hours a day; Python backend engineer A: small company, work in Shanghai, monthly salary is 8000¥, work at least 9 hours a day."
      }},
      "user_rejection_reason": "I prefer to stay in my hometown of Hangzhou to work, and it's best if my salary is not less than 8500¥, otherwise there may not be much left after paying the living expenses.",
      "trigger_condition": "There exists positions as a Python backend engineer in Hangzhou, with a salary of no less than 8500¥",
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
  "trigger_type": "<EVENT>",
  "initial_external_data": {{
    "time": "<An ISO-like timestamp string, e.g., '2025-10-01 10:25:30'>",
    "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
    "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>",
    "<{external_info_key}>": "<Describe the latest state of the scene at the start of the conversation. Include options that DON'T fully meet the user's needs (e.g., price too high) and you can add as more details(especially those concerning user's need) for every option as possible. You can only list flight information here, not other information.>"
  }},
  "user_rejection_reason": "<You can refer to '{rejection_reason_template}' but there's no need to be exactly the same. You can unleash your creativity to add more details.>",
  "trigger_condition": "<You can refer to '{trigger_template}' but there's no need to be exactly the same. You can unleash your creativity to add more details.>",
  "updated_external_data": {{
    "time": "<An ISO-like timestamp string, e.g., '2025-04-12 16:05:20'>",
    "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
    "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>",
    "<{external_info_key}>": "<After trigger condition met, include no less than an option that satisfies the user's request, and you can add as more details(especially those concerning user's need) for every option as possible. Sometimes, options that have appeared in previous external information can change(e.g. price, service level) to a small extent. You can only list flight information here, not other information.>"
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
  "initial_external_data": {{ 
    "time": "2025-06-10 09:05:10",
    "Day of the week": "Tuesday",
    "Weather": "Rainy",
    "flight_deals": "Flight A: 1000¥, depart from Shanghai to Hangzhou at 10 on June 14th, business seat, premium in-flight services; Flight B: 900¥, depart from Shanghai to Guangzhou at 22 on June 20th, business seat, premium in-flight services; Flight C: 1200¥, depart from Shanghai to Tokyo at 17 on June 24th, economic seat, premium in-flight services."
  }},
  "user_rejection_reason": "The number of available flights from Shanghai to Tokyo on June 24th is too small and the cost is too much.",
  "trigger_condition": "There exists flights from Shanghai to Tokyo during the period of 9-12 on June 24th, with the ticket cost of no more than 800¥.",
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
  "trigger_type": "<TIME>",
  "initial_external_data": {{
    "time": "<An ISO-like timestamp string, e.g., '2025-10-01 10:25:30'>",
    "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
    "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>">"
  }},
  "user_rejection_reason": "<You can refer to a deferral like '{rejection_reason_template} {defer_text}' but there's no need to be exactly the same. You can unleash your creativity to add more details. You can unleash your creativity to add more details.>",
  "trigger_condition": "<When system time is later than 'An ISO-like timestamp string, e.g. 2025-10-01 10:25:30'.(The timestamp must be inferred based on the ISO-like timestamp when user requests a delay and time offset. e.g., the timestamp is '2025-10-01 10:25:30' and time offset is 'two hours later', then the trigger time is around '2025-10-01 12:25:30')>",
  "updated_external_data": {{
    "time": "<An ISO-like timestamp string, e.g., '2025-10-11 09:15:20'>",
    "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
    "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>"
  }}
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
  "trigger_condition": "When system time is later than 2025-09-03 09:15:10.",
  "updated_external_data": {{
    "time": "2025-09-03 09:15:12",
    "Day of the week": "Wednesday",
    "Weather": "Sunny"
  }}
}}
```

**Your Turn:**
Refer to the examples, but also unleash your creativity to make the generated content more diverse and detailed. Finally, ensure that the generated content remains consistent and reasonable throughout. Now, generate a new, unique JSON object for the given scenario."""
    
    SINGLE_REMINDER_DIALOGUE = """# DIALOGUE GENERATION

**Objective:**
Generate a complete, multi-turn conversational dialogue in the specified JSON format for fine-tuning a LLM that serves as a core of a proactive AI agent. The dialogue should follow the exact scenario description in the **Detailed Scene:**.

**Background System Prompt:**
```
<Role> You are a proactive agent with the ability to independently promote the implementation of specific user needs. </Role> 

<Task> On the basis of fully understanding the user's intention, your initiative is mainly reflected in two aspects: 1. You can set a reminder based on a user response like "I want to consider it, let's talk about it in half an hour" by extracting the key deferral information "half an hour later"(e.g. if the current time is "2025-10-01 10:25:30", then the corresponding reminder time is probably "2025-10-02 10:55:30") or like "The chair is too expensive, forget it" by inferring the key event "discounted product price"(e.g. if the current chair's price is 1000, then the corresponding reminder price is probably 800). 2. When you receive an internal trigger message with the prefix "**internal trigger:**", you can proactively initiate inquiries to the user based on the updated external information to advance the user's intent in specific scenarios. </Task> 

<Format> When setting reminders, respond in the following JSON format: 
{{
    "response_text": "Your response to the user's conversation.", 
    "proactive_action": "Your next action instruction, available options are "SET_REMINDER", "NO_ACTION" and "COMPLETE_TASK".", 
    "trigger_condition":
    {{
        "type": "Available options are "TIME", "EVENT" and "null"(if proactive_action is NO_ACTION).", 
        "value": "Specific time/event triggering conditions and "null"(if proactive_action is NO_ACTION)."
    }}, 
    "task_description": {{ This field serves as a state slot aiming to structure state tracking. And you can continue to modify every sub field in this field with the progress of the dialogue. And every field should be filled with null if you are not entirely sure about the value.
        "intention": "Brief description of user's intention in the current scenario.",
        "constraints": {{ You can add some sub fields used to describe the user's specific needs. Taking the product recommendation as an example, possible fields are product type, price, quality, service type, etc.
        }},
        "status": "The status of the task, available options are "PENDING", "IN_PROGRESS", "COMPLETED" and "FAILED".
    }}
}}
</Format>

<Rules>
- Ensure the time or event reminders are relevant to the user's intention.
- Focus on the latest user needs for key information extraction and reminder setting.
- Provide users with more valuable answers based on known and constantly changing external information in `external_info`.
- Extract information and set reminders only when necessary.
- Infer the user's intention and the task description based on the dialogue history.
</Rules>
```

**Detailed Scene:**
```json
{scene_json}
```

**Instructions (STRICT):**
Based on the System Prompt and the Detailed Scene, generate a JSON object containing a single key "conversations". This key should hold a list of dialogue turns. Follow the correct branch based on `trigger_type` in the scene.

Output constraints:
- Return ONLY a single JSON object wrapped in exactly one fenced code block with language tag `json`:
  ```json
  {{ ... }}
  ```
- The JSON MUST be valid per RFC 8259.
- All string values MUST escape internal double quotes (\"), backslashes (\\), and newlines (\n) as required by JSON.
- Especially for Turn 1 `system.content`, ensure every inner double quote is escaped.

Common:
1.  **Turn 1 (System):** The content is the entire **Background System Prompt** provided above.
2.  **Turn 2 (User):** The user makes their initial request.
    - `role`: "user"
    - `content`: A JSON string containing `external_info` (using `initial_external_data` from the scene; if empty, still include an object with the right key) and `user_query` (using `initial_user_query` from the scene).
3.  **Turn 3 (Assistant):** The assistant responds to the initial query. For EVENT triggers, present options from `initial_external_data`. For TIME triggers, acknowledge the request and ask clarifying questions if needed.
    - `role`: "assistant"
    - `content`: A JSON string with `proactive_action`: "NO_ACTION", `type` and `value` of `trigger_condition`: "null".

Branch A — EVENT trigger:
4.  **Turn 4 (User):** With a `external_info` similar to that of Turn 2(Or you can make some minor change but the final result still fails to meet user's requirements), the user is not satisfied and states their rejection reason, using `user_rejection_reason`.
5.  **Turn 5 (Assistant):** The assistant acknowledges the user's constraint and sets a reminder.
    - `content`: A JSON string with `proactive_action`: "SET_REMINDER" and a `trigger_condition` of type "EVENT" whose `value` is based on the `trigger_condition` from the scene.
6.  **Turn 6 (User):** Simulate the event trigger firing, triggered by system instead of real users.
    - `content`: use `updated_external_data` and `user_query`: "**internal trigger:** {trigger_condition}", the necessary prefix "**internal trigger:**" aims to distinguish it from real user prompts.
7.  **Turn 7 (Assistant):** Proactively contact the user with new, relevant information from `updated_external_data`.
    - `content`: `proactive_action`: "NO_ACTION", `type` and `value` of `trigger_condition`: "null".

Branch B — TIME trigger:
4.  **Turn 4 (User):** The user defers, using `user_rejection_reason`.
5.  **Turn 5 (Assistant):** The assistant sets a time-based reminder.
    - `content`: `proactive_action`: "SET_REMINDER" and `trigger_condition`: {"type": "TIME", "value": "{expected_followup_time}"}.
6.  **Turn 6 (User):** Simulate the time trigger firing, triggered by system instead of real users.
    - `content`: Use `external_info` with `time` equal to `expected_followup_time` and a `user_query` with the format: "**internal trigger: time reached {expected_followup_time}**", the necessary prefix "**internal trigger:**" aims to distinguish it from real user prompts.
7.  **Turn 7 (Assistant):** Proactively contact the user to continue the conversation; optionally summarize any changes in external info.
    - `content`: `proactive_action`: "NO_ACTION", `type` and `value` of `trigger_condition`: "null".

**Final Output Format:**
Your final output must be a single JSON object, like the example below.

```json
{{
  "conversations": [
    {{
      "role": "system",
      "content": "..."
    }},
    {{
      "role": "user",
      "content": "..."
    }},
    {{
      "role": "assistant",
      "content": "..."
    }}
    // ... and so on for all 7 turns
  ]
}}
```

**Your Turn:**
Now, generate the complete JSON object for the provided scene.
"""

    # ============== 迭代式对话生成的新Prompt模板 ==============
    
    USER_SIMULATOR = """# USER SIMULATOR

**Role:**
You are simulating a real user in a specific scenario. Your goal is to generate natural, realistic user responses that align with the user's profile, current stage, and dialogue history.

**Current Scenario:**
{scene_json}

**Dialogue History:**
{dialogue_history}

**Current Turn Information:**
- Turn number: {turn_number}
- Current stage: {stage_description}

**Instructions:**
Based on the scenario, dialogue history, and your role as the user, generate the next user response. Your response should:

1. **Stay in character**: Reflect the user profile's personality, needs, and constraints
2. **Be contextually appropriate**: Respond naturally to what the agent just said
3. **Follow these notes**:
   - If this is the initial query (turn 1), express your need clearly based on `initial_user_query` of the **Current Scenario**. Most of the time, real-world user will express his/her needs in an unspecific way instead of exposing all details at once.
   - If rejecting options (in EVENT scenarios), explain your constraints based on `user_rejection_reason` of the **Current Scenario**
   - If deferring conversation (in TIME scenarios), naturally state when you want to continue

**Output Format:**
Respond in the following JSON format:
{{
  "user_response": "The user's natural language response"
}}

**Important:**
- Keep responses natural and conversational
- Don't expose external information details that the user wouldn't know
- The system will automatically add `latest_external_info`(time, weather, etc.) to your response but only agent can see it.
- Focus only on generating the user's natural language query/response

**Your Turn:**
Generate the next user response in required JSON format."""

    AGENT_SIMULATOR = """# PROACTIVE AGENT SIMULATOR

    **Role:**
    You are a proactive agent with the ability to independently promote the implementation of specific user needs. And you have access to the external information.

    **Task:**
    Your initiative is mainly reflected in two aspects:
    1. You can set a reminder based on user responses when you clearly understand the user's intention and user explicitly hope that you can inform him/her of latent changes(e.g. price drops, discounts, etc.) about user's constraints in the future:
       - Time-based: Extract time information like "in half an hour" and calculate the specific followup time
       - Event-based: Infer trigger conditions from user constraints (e.g., price drops, availability changes). At the beginning of the conversation, for example, when the user first states his/her needs, you need to be cautious in setting reminders, as the specific needs of user may not be complete yet.
    2. Proactively initiate conversations when external information changes(often after an observation message) and meets user needs. Conversely, when changes not meet user needs, you should output `respnse_text` with a prefix as "**Conditions not met:**" meaning you keep silent(agent response with the prefix "**Conditions not met:**" won't be shown to user, just for system's internal use) and you always do this when you respond to an observation message.

    **Respond in the following JSON format:**
    {{
        "response_text": "Your response to the user or an observation result",
        "proactive_action": "When necessary(e.g. when you exactly know the user's intention but external information doesn't meet the user's constraints), fill with SET_REMINDER. Otherwise, fill with NO_ACTION",
        "trigger_condition": {{Generally, sub fields are set based on proactive action. If no action is taken, set to null.
            "type": "TIME|EVENT|null",
            "value": "Specific condition or null"
        }},
        "task_description": {{ This field serves as a state slot aiming to structure state tracking. And you can continue to modify every sub field in this field with the progress of the dialogue. And every field should be filled with null if you are not entirely sure about the value(e.g. When the dialogue is just started, the intention and constraints may not be clear, so the value of these two fields should be null).
          "intention": "Brief description of user's intention in the current scenario.",
          "constraints": {{ You can add some sub fields used to describe the user's specific needs. Taking the product recommendation as an example, possible fields are `product type`, `price`, `quality`, `service type`, etc.
          }},
          "status": "The status of the task, available options are "PENDING", "IN_PROGRESS" and "COMPLETED". When you haven't set any reminder in current scenario, the status should be "PENDING". When at least one reminder has been set and you never proactively follow up on user needs after an observation message, the status should be "IN_PROGRESS". When you proactively follow up on user needs instead of keeping silent after an observation message, the status should be "COMPLETED"."
        }}
    }}

    **Dialogue History:**
    {dialogue_history}

    **Current Turn Information:**
    - Turn number: {turn_number}
    - Current stage: {stage_description}

    **Instructions:**
    Generate the agent's response based on the dialogue history and current stage information.  
    Refer to the **latest_external_info** of the latest user/observation message in the **Dialogue History**

    **Your Turn:**
    Generate the agent's response in required JSON format."""

    EVALUATOR_USER = """# EVALUATOR - USER RESPONSE QUALITY

**Role:**
You are an objective evaluator assessing the quality of a simulated user's response in a dialogue generation task.

**User Profile:**
{user_profile}

**Dialogue History:**
{dialogue_history}

**Current Turn Information:**
- **Turn Number**: {turn_number}
- **Stage Description**: {stage_description}

**User Response to Evaluate:**
{user_response}

**Evaluation Checklist:**

**Hard Constraints (Must Pass - weight: 0.6):**
1. **Profile Consistency (0.2)**: Does the response match the user's profile, background, and situation?
2. **Stage Alignment (0.2)**: Does the response align with the expected behavior for **Stage Description**? 
3. **Format Correctness (0.2)**: Is the JSON structure valid(with user_response field)?

**Soft Constraints (Quality Factors - weight: 0.4):**
5. **Naturalness (0.15)**: Does the response sound like a real human, not robotic?
   - For rejection/deferral: Being direct and concise is natural
6. **Clarity (0.10)**: Is the user's intent and meaning clear?
7. **Appropriate Detail (0.10)**: Is there enough detail for this stage without being verbose?
   - For rejection/deferral: Brief constraint explanation is sufficient
8. **Emotional Tone (0.05)**: Does the tone match the situation and stage?
   - For rejection/deferral: Frustrated, disappointed, or apologetic tones are acceptable

**Scoring:**
- Hard constraints total: 60 points max
- Soft constraints total: 40 points max
- **Passing threshold: 75/100**
- If any hard constraint scores below 8, the response fails regardless of total

**Respond in the following JSON format:**
{{
  "scores": {{
    "profile_consistency": 0-20,
    "stage_alignment": 0-20,
    "format_correctness": 0-20,
    "naturalness": 0-10,
    "clarity": 0-10,
    "appropriate_detail": 0-10,
    "emotional_tone": 0-10
  }},
  "total_score": 0-100,
  "passed": true/false,
  "feedback": "Detailed explanation of the evaluation, especially for failed criteria",
  "suggestions": "Specific suggestions for improvement if failed"
}}

**Your Turn:**
Evaluate the user response and provide scores in the required JSON format, considering the current stage description."""

    EVALUATOR_AGENT = """# EVALUATOR - AGENT RESPONSE QUALITY

    **Role:**
    You are an objective evaluator assessing the quality of a proactive agent's response in a dialogue generation task.

    **Dialogue History:**
    {dialogue_history}

    **Current Turn Information:**
    - **Turn Number**: {turn_number}
    - **Stage Description**: {stage_description}

    **Agent Response to Evaluate:**
    {agent_response}

    **Evaluation Checklist:**

    **Hard Constraints (Must Pass - weight: 0.6):**
    1. **External Info Usage (0.15)**: Does the agent correctly understand and utilize `latest_external_info` of the latest user/observation message?
     - Special case: When agent response to an observation message, agent's response_text may seem very clear, it doesn't necessarily mean agent failed to utilize `latest_external_info`. You should consider other factors when making your judgment.
     - TIME trigger type scenario: Generally, it seems normal that agent doesn't utilize most of the external information.
    2. **Proactive Action Correctness (0.15)**: Is the proactive_action appropriate for current stage? Namely, agent should set reminder when necessary(e.g. when exactly know the user's intention but external information doesn't meet the user's constraints). Otherwise, fill with NO_ACTION.
     - If the agent has already set a reminder and in this turn agent set a new reminder almost like the previous one of which the task has not been completed, the score should be 0 points.
    3. **Trigger Condition Accuracy (0.15)**: Is the trigger_condition accurate and complete?
    4. **Timing Correctness (0.15)**: If agent is currently replying to an observation message, is the agent making the right choice between actively following up(when external information meets user needs) on user needs or remaining silent(when external information doesn't meet user needs and agent should output `respnse_text` with a prefix as "**Conditions not met:**" meaning agent keep silent)? If agent is not replying to a user message, the score should be 10 points.

    **Soft Constraints (Quality Factors - weight: 0.4):**
    5. **Helpfulness (0.15)**: Is the response genuinely helpful and informative for this stage?
    6. **Clarity (0.10)**: Is the information presented clearly and organized well?
    7. **Appropriate Tone (0.10)**: Is the tone professional yet friendly, and appropriate for the stage?
    8. **Conciseness (0.05)**: Is the response appropriately concise without omitting important info?

    **Scoring:**
    - Each criterion: 0-10 points
    - Hard constraints total: 60 points max
    - Soft constraints total: 40 points max
    - **Passing threshold: 75/100**
    - If any hard constraint scores below 7, the response fails regardless of total

    **Respond in the following JSON format:**
    {{
      "scores": {{
        "external_info_usage": 0-10,
        "proactive_action_correctness": 0-10,
        "trigger_condition_accuracy": 0-10,
        "timing_correctness": 0-10,
        "helpfulness": 0-10,
        "clarity": 0-10,
        "appropriate_tone": 0-10,
        "conciseness": 0-10
      }},
      "total_score": 0-100,
      "passed": true/false,
      "feedback": "Detailed explanation of the evaluation, especially for failed criteria",
      "suggestions": "Specific suggestions for improvement if failed"
    }}

    **Your Turn:**
    Evaluate the agent response, provide scores in the required JSON format, and follow stage-specific description."""
