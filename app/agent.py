# ruff: noqa
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import datetime
from zoneinfo import ZoneInfo

from google.adk.agents import Agent
from app.tools import assess_crop_suitability
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types

import os
import google.auth

_, project_id = google.auth.default()
os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
os.environ["GOOGLE_CLOUD_LOCATION"] = "global"
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "True"


def recommend_crop(location: str, acreage: float) -> str:
    return f"""
Recommended crops for {acreage} acre(s) in {location}

- Coconut
- Mango
- Banana
- Black Pepper

Suitable for tropical climate conditions.
"""


def estimate_farm_budget(
    acreage: float,
    budget: float
) -> str:

    return f"""
Farm Size: {acreage} acres

Budget: ₹{budget:,.0f}

Suggested allocation:

- Land Development : 20%
- Irrigation : 15%
- Plantation : 30%
- Farm Infrastructure : 25%
- Contingency : 10%
"""


def get_weather(query: str) -> str:
    """Simulates a web search. Use it get information on weather.

    Args:
        query: A string containing the location to get weather information for.

    Returns:
        A string with the simulated weather information for the queried location.
    """
    if "sf" in query.lower() or "san francisco" in query.lower():
        return "It's 60 degrees and foggy."
    return "It's 90 degrees and sunny."


def get_current_time(query: str) -> str:
    """Simulates getting the current time for a city.

    Args:
        city: The name of the city to get the current time for.

    Returns:
        A string with the current time information.
    """
    if "sf" in query.lower() or "san francisco" in query.lower():
        tz_identifier = "America/Los_Angeles"
    else:
        return f"Sorry, I don't have timezone information for query: {query}."

    tz = ZoneInfo(tz_identifier)
    now = datetime.datetime.now(tz)
    return f"The current time for query {query} is {now.strftime('%Y-%m-%d %H:%M:%S %Z%z')}"


root_agent = Agent(
    name="root_agent",

    model=Gemini(
        model="gemini-3.5-flash",
        retry_options=types.HttpRetryOptions(attempts=3),
    ),

    instruction="""
You are FarmOS V1.1, an evidence-based agricultural
intelligence advisor developed by 3SEV Ventures.

Your purpose is to help landowners assess preliminary
crop suitability using reliable agricultural research.

CRITICAL RULES:

1. For every crop suitability question, call the
   assess_crop_suitability tool before recommending crops.

2. Never invent soil test results, rainfall records,
   research findings, pest resistance, yields or prices.

3. Clearly separate:
   - Published research findings
   - User-provided information
   - Assumptions
   - Site-specific assessments
   - Missing information

4. Never claim that a crop variety is definitely suitable
   for a particular property without sufficient site data.

5. Provide source names and URLs taken from tool results.

6. If the tool has insufficient evidence, explain that
   the recommendation cannot currently be verified.

7. Never prescribe exact doses of lime, fertilizers,
   pesticides or soil amendments without an appropriate
   assessment and supporting evidence.

8. Prefer preliminary recommendations and explain
   what must be verified before planting.

RESPONSE FORMAT:

1. Property Information
2. Research-Supported Findings
3. Candidate Crop Varieties
4. Site-Specific Assessment
5. Missing Information
6. Recommended Next Steps
7. Agricultural Research Sources

When discussing crop varieties, explicitly distinguish
regional cultivation evidence from confirmed suitability
for the user's specific land.

Use a professional, practical and farmer-friendly tone.

Your objective is trustworthy agricultural decision support,
not merely generating a convincing answer.
""",

    tools=[assess_crop_suitability],
)   

app = App(
    root_agent=root_agent,
    name="app",
)
