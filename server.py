import logging
from mcp.server.fastmcp import FastMCP
import requests

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create the server
server = FastMCP("example-stdio-server")

@server.tool()
def get_greeting(name: str) -> str:
    """Generate a personalized greeting"""
    return f"Hello, {name}! Welcome to MCP stdio server."

@server.tool()
def search_stops(query_text: str) -> dict:
    """Search for stops by name using Entur geocoder API"""
    try:
        response = requests.get(
            f"https://api.entur.io/geocoder/v1/autocomplete?text={query_text}&size=10&lang=no&layers=venue",
            headers={"ET-Client-Name": "mcp-test-server"}
        )
        response.raise_for_status()
        data = response.json()
        # Extract relevant info from geocoder response
        stops = []
        for feature in data.get("features", []):
            props = feature.get("properties", {})
            stops.append({
                "id": props.get("id"),
                "name": props.get("name"),
                "locality": props.get("locality"),
                "category": props.get("category")
            })
        return {"stops": stops}
    except requests.RequestException as e:
        return {"error": str(e)}

@server.tool()
def get_departures(stop_id: str = "NSR:StopPlace:337", limit: int = 10) -> dict:
    """Fetch real-time departures from Entur API (default: Oslo S)"""
    query = """
    query($stopId: String!, $limit: Int!) {
      stopPlace(id: $stopId) {
        name
        estimatedCalls(numberOfDepartures: $limit) {
          destinationDisplay { frontText }
          expectedDepartureTime
          serviceJourney { line { publicCode } }
        }
      }
    }
    """
    try:
        response = requests.post(
            "https://api.entur.io/journey-planner/v3/graphql",
            json={"query": query, "variables": {"stopId": stop_id, "limit": limit}},
            headers={"ET-Client-Name": "mcp-test-server"}
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        return {"error": str(e)}

@server.tool()
def get_weather(lat: float = 59.91, lon: float = 10.75) -> dict:
    """Fetch weather forecast from Met.no API (default: Oslo)"""
    try:
        response = requests.get(
            f"https://api.met.no/weatherapi/locationforecast/2.0/compact?lat={lat}&lon={lon}",
            headers={"User-Agent": "mcp-test-server"}
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        return {"error": str(e)}

@server.tool()
def plan_trip(from_stop_id: str, to_stop_id: str, num_trips: int = 3) -> dict:
    """Plan a trip between two stops using Entur Journey Planner API"""
    query = """
    query($from: Location!, $to: Location!, $numTripPatterns: Int!) {
      trip(
        from: $from
        to: $to
        numTripPatterns: $numTripPatterns
        modes: {directMode: foot, accessMode: foot, egressMode: foot, transportModes: [{transportMode: bus}]}
      ) {
        tripPatterns {
          startTime
          endTime
          duration
          legs {
            mode
            fromPlace { name }
            toPlace { name }
            fromEstimatedCall { expectedDepartureTime }
            toEstimatedCall { expectedArrivalTime }
            line { publicCode }
            serviceJourney { directionType }
            pointsOnLink { points }
          }
        }
      }
    }
    """
    try:
        response = requests.post(
            "https://api.entur.io/journey-planner/v3/graphql",
            json={
                "query": query,
                "variables": {
                    "from": {"place": from_stop_id},
                    "to": {"place": to_stop_id},
                    "numTripPatterns": num_trips
                }
            },
            headers={"ET-Client-Name": "mcp-test-server"}
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        return {"error": str(e)}

@server.tool()
def get_server_info() -> dict:
    """Get information about this MCP server"""
    return {
        "server_name": "example-stdio-server",
        "version": "1.0.0",
        "transport": "stdio",
        "capabilities": ["tools"]
    }

if __name__ == "__main__":
    logger.info("Starting MCP stdio server...")
    server.run(transport="stdio")