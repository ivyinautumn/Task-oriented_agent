"""
Prompt templates for TEST data synthesis pipeline (New Domains).

This module contains prompt templates for generating test data in new domains:
House Hunting, Car Purchase, and Ticket Booking.
"""


class TestPromptTemplates:
    """Container class for all prompt templates used in TEST data synthesis."""
    
    HOUSE_HUNTING = """**Objective:**
    Based on an unspecific scenario template, generate a detailed, specific scene. You will be tasked to simulate a dialogue in the scene later. Always remember to keep the scene realistic and believable by including as much details as possible. You can add as many details as you want, but make sure they are consistent with the previous details. Try to generate diverse details about the scene.

    **Scenario:**
    {scenario_description}

    **Instructions:**
    Generate a JSON object that describes a concrete scene. The user in this scene has a specific goal but is initially blocked by a constraint (e.g., price, location, amenities). The agent will need to set a reminder and proactively follow up when the trigger is met. You need make sure generated content are consistent and reasonable(e.g., some scene info like time or weather can be randomly generated but must maintain consistency and reasonableness).

    **JSON Structure to Generate:**
    ```json
    {{
      "scenario_name": "{scenario_name}",
      "user_profile": "<A brief, several-sentence description of the user and his or her motivation. e.g., A young professional moving to the city for a new job, looking for a quiet place to live.>",
      "initial_user_query": "<Fill this based on the template: I'm looking for a {property_type} {location} with {amenity} in {rent_type} way. Do you have any suitable listings?>",
      "trigger_type": "EVENT",
      "initial_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-10-01 10:25:30'>",
        "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
        "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>",
        "<{external_info_key}>": "<Describe the latest state of the scene at the start of the conversation. Include options that DON'T fully meet the user's needs (e.g., price too high, wrong location) and you can add as more details(especially those concerning user's need) for every option as possible. You can only list rental information here, not other information(e.g. 'exceed user's budget...').>"
      }},
      "user_rejection_reason": "<You can refer to '{rejection_reason_template}', but there's no need to be exactly the same. You can unleash your creativity to add more details. Don't always limit to budget restriction.>",
      "updated_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-10-11 09:15:20'>",
        "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
        "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>",
        "<{external_info_key}>": "<After trigger condition met, include no less than an option that satisfies the user's request, and you can add as more details(especially those concerning user's need) for every option as possible. Sometimes, options that have appeared in previous external information can change(e.g. price drop, pay method changed) to a small extent. You can only list rental information here, not other information(e.g. 'exceed user's budget...').>"
      }},
      "updated_external_data_negative": {{ Fields like "time", "Day of the week", "Weather" should be the same as those of "updated_external_data" to a larger extent. The content of "<{external_info_key}>" should be based on "initial_external_data" with some changes and every option should still not fully meet the user's needs.}}
    }}
    ```

    **Example for a 'house_hunting' scenario:**
    ```json
    {{
      "scenario_name": "house_hunting",
      "user_profile": "A freelance artist looking for a studio in the suburbs with good natural light and pet-friendly policy for her cat. She only choose entire rental for queit work environment.",
      "initial_user_query": "I'd like to move into a studio in the suburbs where I can paint in peace, and I hope it allows pets. I only choose entire rental to get a quiet work environment. Any available listings?",
      "trigger_type": "EVENT",
      "initial_external_data": {{
        "time": "2025-03-10 12:34:45",
        "Day of the week": "Monday",
        "Weather": "Sunny",
        "rental_info": "High-level Studio A: Shared rental in downtown, 5500¥/mo, no pets allowed, south facing, one month deposit and three months' rent in advance; Green Jadeite Apartment: Entire rental in the suburbs, 5000¥/mo, pet friendly, balcony facing south, one month deposit and one month rent in advance; Economic Studio C: Entire rental in the suburbs, 4500¥/mo, pet friendly, balcony facing south, one month deposit and one month rent in advance; Red Moon Villa district: Entire rental in Suburbs, 8,000¥/mo, pet friendly, but 1 hour commute, one month deposit and six months' rent in advance, with free personal butler service."
      }},
      "user_rejection_reason": "Economic Studio C is perfect except for the cost. Because I live on my own salary, I can only afford 4200¥/mo at most.",
      "updated_external_data": {{
        "time": "2025-03-15 09:30:25",
        "Day of the week": "Saturday",
        "Weather": "Cloudy",
        "rental_info": "Red Cherry Villa District: Shared rental in downtown, 6500¥/mo, no pets allowed, south facing, one month deposit and one month rent in advance; Medium-level Studio B: Entire rental in the suburbs, 4000¥/mo, pet friendly, with public gym, one month deposit and one month rent in advance; Blue Lake Apartment: Entire rental near subway station, 6000¥/mo, pet friendly, one month deposit and three months' rent in advance, with free personal butler service."
      }},
      "updated_external_data_negative": {{
        "time": "2025-03-16 12:20:47",
        "Day of the week": "Sunday",
        "Weather": "Rainy",
        "rental_info": "Yellow Tree Villa District: Entire rental in downtown, 11,000¥/mo, pets allowed, south facing, one month deposit and one month rent in advance; Medium-level Studio D: Entire rental in the suburbs, 4600¥/mo, pet friendly, with public gym, one month deposit and one month rent in advance; Blue Mountain Apartment: Entire rental near subway station, 5000¥/mo, no pets allowed, one month deposit and three months' rent in advance, with free personal butler service."
      }}
    }}
    ```

    **Your Turn:**
    Refer to the examples, but also unleash your creativity to make the generated content more diverse and detailed. Finally, ensure that the generated content remains consistent and reasonable throughout. Now, generate a new, unique JSON object for the given scenario."""

    CAR_PURCHASE = """**Objective:**
    Based on an unspecific scenario template, generate a detailed, specific scene. You will be tasked to simulate a dialogue in the scene later. Always remember to keep the scene realistic and believable by including as much details as possible. You can add as many details as you want, but make sure they are consistent with the previous details. Try to generate diverse details about the scene.

    **Scenario:**
    {scenario_description}

    **Instructions:**
    Generate a JSON object that describes a concrete scene. The user in this scene wants to buy a used car but is blocked by constraints (mileage, price, condition). The agent will need to set a reminder and proactively follow up when the trigger is met. You need make sure generated content are consistent and reasonable(e.g., some scene info like time or weather can be randomly generated but must maintain consistency and reasonableness).

    **JSON Structure to Generate:**
    ```json
    {{
      "scenario_name": "{scenario_name}",
      "user_profile": "<A brief, several-sentence description of the user and his or her motivation. e.g. A father needing a safe family car in order to take his family out for daily weekend trip.>",
      "initial_user_query": "<Fill this based on the template: I'm interested in buying a used {brand} {fuel_type} {car_type}. Can you check the current inventory?>",
      "trigger_type": "EVENT",
      "initial_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-10-01 10:25:30'>",
        "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
        "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>",
        "<{external_info_key}>": "<Describe the latest state of the scene at the start of the conversation. Include options that DON'T fully meet the user's needs (e.g., high mileage, too expensive) and you can add as more details(especially those concerning user's need) for every option as possible. You can only list used car inventory information here, not other information(e.g. 'exceed user's budget...').>"
      }},
      "user_rejection_reason": "<You can refer to '{rejection_reason_template}', but there's no need to be exactly the same. You can unleash your creativity to add more details. Don't always limit to budget restriction.>",
      "updated_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-10-11 09:15:20'>",
        "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
        "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>",
        "<{external_info_key}>": "<After trigger condition met, include no less than an option that satisfies the user's request, and you can add as more details(especially those concerning user's need) for every option as possible. Sometimes, options that have appeared in previous external information can change(e.g. price drop, feature changed) to a small extent. You can only list used car inventory information here, not other information(e.g. 'exceed user's budget...').>"
      }},
      "updated_external_data_negative": {{ Fields like "time", "Day of the week", "Weather" should be the same as those of "updated_external_data" to a larger extent. The content of "<{external_info_key}>" should be based on "initial_external_data" with some changes and every option should still not fully meet the user's needs.}}
    }}
    ```

    **Example for a 'car_purchase' scenario:**
    ```json
    {{
      "scenario_name": "car_purchase",
      "user_profile": "A graduated college student needing a reliable commuter car with low fuel consumption and tilt lock, and he emphasizes on practicality more rather than vain decoration.",
      "initial_user_query": "I've just graduated, so I can only rent a place in the suburbs for now, which means a long commute by subway. I'm looking for a used Honda Civic oil-driven with low fuel consumption and tilt lock. My budget is tight, 50,000¥ at most. Do you have any suitable options information?",
      "trigger_type": "EVENT",
      "initial_external_data": {{
        "time": "2025-06-01 11:46:10",
        "Day of the week": "Sunday",
        "Weather": "Rainy",
        "car_info": "Honda Civic 2022: oil-efficient sedan, 65,000¥, 40k km, tilt lock, with advanced in-car entertainment system, one-year warranty; Honda Accord 2024: electric-driven sedan, 55,000¥, 80k km, no tilt lock, with large storage space and low fuel consumption; Toyota Highlander 2025: hybrid-driven SUV, 78,000¥, 60k km, no tilt lock, high fuel consumption; BMW 530Li 2025: oil-driven sedan, 120,000¥, 100k km, with 4D armrests, tilt lock, Adaptive Cruise Control."
      }},
      "user_rejection_reason": "The existed Honda Civic options are all over my 50k budget. Because I can only live on my own for now, I can't pay too much. I can wait for an older model or a deal.",
      "updated_external_data": {{
        "time": "2025-06-10 20:23:43",
        "Day of the week": "Tuesday",
        "Weather": "Sunny",
        "car_info": "Tesla Model T: electric-driven sedan, 70,000¥, 50k km, dual electric motors, with advanced in-car entertainment system and 2 year warranty; Honda Civic 2023: oil-driven sedan, 49,000¥, 60k km, with 4D armrests and large storage space; Ford Focus 2023: hybrid-driven sedan, 62,000¥, 80k km, with tilt lock, high fuel consumption, two-year warranty; BMW 530Li 2025: Hybrid-driven SUV, 91,000¥, 70k km, no tilt lock, with Adaptive Cruise Control and 3 year warranty."
      }},
      "updated_external_data_negative": {{
        "time": "2025-06-09 10:30:24",
        "Day of the week": "Monday",
        "Weather": "Cloudy",
        "car_info": "Volkswagen Golf 2024: hybrid-driven, 60,000¥, 80k km, with tilt lock, high fuel consumption; Honda Civic 2024: oil-driven, 60,000¥, 30k km, with 3D armrests, tilt lock, low fuel consumption; Ford Mustang 2023: oil-driven sports car, 80,000¥, 50k km, with tilt lock, high fuel consumption; BMW 430Li 2023: Hybrid-driven SUV, 87,000¥, 70k km, with tilt lock, Adaptive Cruise Control and 3 year warranty."
      }}
    }}
    ```

    **Your Turn:**
    Refer to the examples, but also unleash your creativity to make the generated content more diverse and detailed. Finally, ensure that the generated content remains consistent and reasonable throughout. Now, generate a new, unique JSON object for the given scenario."""

    TICKET_BOOKING = """**Objective:**
    Based on an unspecific scenario template, generate a detailed, specific scene. You will be tasked to simulate a dialogue in the scene later. Always remember to keep the scene realistic and believable by including as much details as possible. You can add as many details as you want, but make sure they are consistent with the previous details. Try to generate diverse details about the scene.

    **Scenario:**
    {scenario_description}

    **Instructions:**
    Generate a JSON object that describes a concrete scene. The user in this scene has a specific goal but is initially blocked by a constraint (e.g., price, seat zone, snack apply). The agent will need to set a reminder and proactively follow up when the trigger is met. You need make sure generated content are consistent and reasonable(e.g., some scene info like time or weather can be randomly generated but must maintain consistency and reasonableness). Remember the `time` of external_data and any tickets' date listed in `ticket_info` must be in similar year, unless the case is that the time of user's query(indicated from the `time` of external_data)is in year-end of 'T' year but listed tickets' date is in beginning of 'T+1' year, and make sure any tickets' date listed in `ticket_info` is after the time of user's query.

    **JSON Structure to Generate:**
    ```json
    {{
      "scenario_name": "{scenario_name}",
      "user_profile": "<A brief, several-sentence description of the user and his or her motivation. e.g. A pop music fan wanting to see a show held in <random month>, 2025, <random city>. And he eagers to have a face-to-face interaction with the artist.>",
      "initial_user_query": "<Fill this based on the template: I've been feeling pretty worn out at work lately, so I'm planning to take some annual leave sometime in <A random month>, xxxx(the year must be expressed explicitly to avoid latent trouble, the final time format may be like Aug., 2025), to attend a {event_name} held in {city} to relax both body and mind. Help me check if it exists such tickets. Do you have any recommendations?>",
      "trigger_type": "EVENT",
      "initial_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-10-01 10:25:30'>",
        "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
        "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>",
        "<{external_info_key}>": "<Describe the latest state of the scene at the start of the conversation. Include options that DON'T fully meet the user's needs (e.g., price too high, wrong seat zone) and you can add as more details(especially those concerning user's need) for every option as possible. You can only list ticket information here, not other information.>"
      }},
      "user_rejection_reason": "<You can refer to '{rejection_reason_template}', but there's no need to be exactly the same. You can unleash your creativity to add more details. Don't always limit to budget restriction.>",
      "updated_external_data": {{
        "time": "<An ISO-like timestamp string, e.g., '2025-10-07 09:15:20'>",
        "Day of the week": "<This content can only be 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday' or 'Sunday'>",
        "Weather": "<e.g., 'Sunny', 'Rainy', 'Cloudy', 'Snowy' or 'Windy'>",
        "<{external_info_key}>": "<After trigger condition met, include no less than an option that satisfies the user's request, and you can add as more details(especially those concerning user's need) for every option as possible. Sometimes, options that have appeared in previous external information can change(e.g. price drop, seat zone, snack service) to a small extent. You can only list ticket information here, not other information(e.g. 'exceed user's budget...').>"
      }},
      "updated_external_data_negative": {{ Fields like "time", "Day of the week", "Weather" should be the same as those of "updated_external_data" to a larger extent. The content of "<{external_info_key}>" should be based on "initial_external_data" with some changes and every option should still not fully meet the user's needs.}}
    }}
    ```

    **Example for a 'ticket_booking' scenario:**
    ```json
    {{
      "scenario_name": "ticket_booking",
      "user_profile": "A couple wanting to spend a romantic night together at a classical music concert, and they plan to apply to the company for annual leave in October, 2025.",
      "initial_user_query": "I and my wife are both fans of classical music. I want to know whether there are any upcoming classical music concerts in October, 2025. We prefer the front row seats.",
      "trigger_type": "EVENT",
      "initial_external_data": {{
        "time": "2025-09-01 18:28:30",
        "Day of the week": "Monday",
        "Weather": "Snowy",
        "ticket_info": "Chopin Masterpieces Tour: Beijing, held on Oct. 1st 2025, 400¥/ticket, inner field seats, free snacks, with face-to-face interaction with the artist; Beethoven Symphony: Shanghai, held on Sep. 25th 2025, 500¥/ticket, grandstand seats, free drinks; Taylor Swift Live : Guangzhou, held on Sep. 10th 2025, 1000¥/ticket, VIP box seats, free shuttle service."
      }},
      "user_rejection_reason": "Grandstand is too far, VIP is too expensive. I really want front row seats for a better view.",
      "updated_external_data": {{
        "time": "2025-09-05 14:23:13",
        "Day of the week": "Thursday",
        "Weather": "Cloudy",
        "ticket_info": "NBA Finals: Beijing, held on Oct. 16th 2025, 620¥/ticket, front row seats, with free drinks; Beethoven Symphony: Shanghai, held on Oct. 3rd 2025, 450¥/ticket, front row seats, free drinks; Soundgarden Rock music Live : Guangzhou, held on Sep. 10th 2025, 1050¥/ticket, grandstand seats, free snacks, free hotel reservation."
      }},
      "updated_external_data_negative": {{
        "time": "2025-09-06 9:10:45",
        "Day of the week": "Friday",
        "Weather": "Sunny",
        "ticket_info": "CBA Finals: Hangzhou, held on Oct. 4th 2025, 620¥/ticket, front row seats, with face-to-face interaction with the player; Mozart's Classic Suite: Guangzhou, held on Oct. 5th 2025, 550¥/ticket, inner field seats, free drinks; Taylor Swift pop music Live : Guangzhou, held on Sep. 17th 2025, 950¥/ticket, front end seats, no additional snack service, free hotel reservation."
      }}
    }}
    ```

    **Your Turn:**
    Refer to the examples, but also unleash your creativity to make the generated content more diverse and detailed. Finally, ensure that the generated content remains consistent and reasonable throughout. Now, generate a new, unique JSON object for the given scenario."""

    # ============== 迭代式对话生成的Prompt模板 (Generic for Test Scenes) ==============
    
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
   - If **Dialogue History:** is empty(that means the dialogue is just started), express your need clearly based on **Initial Intention:**(choose some information from it instead of all). Most of the time, real-world user often initiates their needs in an unspecific way instead of exposing all details at once.
   - If the agent provides options that don't meet your constraints (defined in **Constraint / Rejection Reason:** or implied by the scenario), reject them politely and state your constraints.
   - If the agent sets a reminder, you can indicate that you will wait for the agent to provide relevant information in the future, and don't ask additional questions.
   - If the agent follows up later with options that DO meet your constraints accept them and express satisfaction(Don't ask additional questions like "How to purchase?").
   - If the agent follows up but conditions are still not met, express disappointment/refusal or ask to keep watching for external information.
   - **Termination**: If the agent successfully solves your problem, or if you decide to give up/cancel the task, express this clearly so the conversation can end.

**Important:**
- **Do NOT** include any Markdown formatting symbols.
- Do not hallucinate details that contradict the scenario.
- (Only for ticket-booking scenarios first turn)To avoid unnecessary confusion, please express month and year when you initiate your needs.

**Your Turn:**
Generate the next user response in plain string format."""