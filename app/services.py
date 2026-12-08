"""Application rules, including shortest-path calculation and fare pricing."""
import heapq
from app.config import FARE_PER_KM


class RideService:
    def __init__(self, repository):
        self.repository = repository

    @staticmethod
    def shortest_path(start, end, route_rows):
        if start == end:
            raise ValueError("Pickup and destination must be different places.")
        graph = {}
        for row in route_rows:
            a, b, distance = row["a"], row["b"], float(row["distance_km"])
            graph.setdefault(a, []).append((b, distance))
            graph.setdefault(b, []).append((a, distance))
        distances = {start: 0.0}
        previous = {}
        queue = [(0.0, start)]
        while queue:
            current_distance, place = heapq.heappop(queue)
            if current_distance > distances.get(place, float("inf")):
                continue
            if place == end:
                break
            for neighbour, edge_distance in graph.get(place, []):
                candidate = current_distance + edge_distance
                if candidate < distances.get(neighbour, float("inf")):
                    distances[neighbour] = candidate
                    previous[neighbour] = place
                    heapq.heappush(queue, (candidate, neighbour))
        if end not in distances:
            raise ValueError("No simulated route connects these places.")
        path = [end]
        while path[-1] != start:
            path.append(previous[path[-1]])
        path.reverse()
        return path, distances[end]

    def calculate_fare(self, pickup, destination):
        path, distance = self.shortest_path(pickup, destination, self.repository.get_routes())
        return path, distance, round(distance * FARE_PER_KM, 2)

    def save_quote(self, customer_id, pickup, destination, vehicle_type, schedule, ride_time, distance, fare, booking_id=None):
        return self.repository.save_quote(customer_id, pickup, destination, vehicle_type,
                                          schedule, ride_time, distance, fare, booking_id)
