from django.db import models

class Repository(models.Model):
    url = models.URLField(unique=True)
    name = models.CharField(max_length=255)
    last_analyzed_at = models.DateTimeField(auto_now=True)
    local_path = models.CharField(max_length=512, blank=True, null=True)

    def __str__(self):
        return self.name

class ResearchSession(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]

    repository = models.ForeignKey(Repository, on_delete=models.CASCADE, related_name='sessions')
    question = models.TextField()
    answer = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    total_tokens = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Session {self.id} - {self.repository.name}"

class AgentFinding(models.Model):
    session = models.ForeignKey(ResearchSession, on_delete=models.CASCADE, related_name='findings')
    tool_name = models.CharField(max_length=100, blank=True, null=True)
    tool_input = models.JSONField(blank=True, null=True)
    tool_output = models.TextField(blank=True, null=True)
    thought = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Finding for {self.session.id} at {self.created_at}"
