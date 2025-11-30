from django.db import models

# Create your models here.
from django.db import models

class Task(models.Model):
    title = models.CharField(max_length=200)
    due_date = models.DateField()
    estimated_hours = models.PositiveIntegerField(default=1)
    importance = models.PositiveIntegerField(default=5)  # 1–10

    # used so JSON can refer to tasks by ID like "T1", "T2"
    external_id = models.CharField(max_length=50, unique=True)

    # store list of dependency IDs, e.g. ["T1", "T2"]
    dependencies = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title
