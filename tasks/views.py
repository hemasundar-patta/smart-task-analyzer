from django.shortcuts import render

# Create your views here.
import json
from datetime import date

from django.http import JsonResponse
from rest_framework.decorators import api_view
from rest_framework import status

from .scoring import score_tasks
from .serializers import TaskSerializer
from .models import Task


@api_view(["POST"])
def analyze_tasks(request):
    """
    POST /api/tasks/analyze/?strategy=...
    Accepts a list of tasks (JSON array) and returns them scored & sorted.
    """
    strategy = request.GET.get("strategy", "smart_balance")

    try:
        if isinstance(request.data, list):
            tasks_data = request.data
        else:
            tasks_data = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse(
            {"error": "Invalid JSON payload, expected an array of tasks."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    serializer = TaskSerializer(data=tasks_data, many=True)
    if not serializer.is_valid():
        return JsonResponse(
            {"error": "Invalid task data.", "details": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    scored_result = score_tasks(serializer.validated_data, strategy=strategy)
    return JsonResponse(scored_result, status=status.HTTP_200_OK, safe=False)


@api_view(["GET"])
def suggest_tasks(request):
    """
    GET /api/tasks/suggest/
    Returns top 3 tasks to work on today using smart_balance strategy.
    Uses tasks saved in DB.
    """
    strategy = "smart_balance"

    qs = Task.objects.all()

    candidates = []
    for t in qs:
        candidates.append(
            {
                "external_id": t.external_id,
                "title": t.title,
                "due_date": t.due_date,
                "estimated_hours": t.estimated_hours,
                "importance": t.importance,
                "dependencies": t.dependencies,
            }
        )

    scored = score_tasks(candidates, strategy=strategy)
    top3 = scored["tasks"][:3]

    return JsonResponse(
        {
            "strategy": strategy,
            "tasks": top3,
            "warnings": scored.get("warnings", []),
            "note": "Top 3 suggested tasks for today using Smart Balance strategy.",
        },
        status=status.HTTP_200_OK,
    )
