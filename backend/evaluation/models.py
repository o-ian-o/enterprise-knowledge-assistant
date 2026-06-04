from django.db import models

class EvaluationRun(models.Model):
    METHOD_CHOICES = (
        ('rag', 'RAG'),
        ('tfidf', 'TF-IDF'),
        ('hybrid', 'Hybrid'),
        ('comparison', 'Comparison (TF-IDF vs RAG)'),
    )
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    )

    name = models.CharField(max_length=255)
    method = models.CharField(max_length=20, choices=METHOD_CHOICES)
    num_questions = models.PositiveIntegerField(default=0)
    
    avg_faithfulness = models.FloatField(null=True, blank=True)
    avg_relevancy = models.FloatField(null=True, blank=True)
    avg_hallucination_score = models.FloatField(null=True, blank=True)
    avg_context_precision = models.FloatField(null=True, blank=True)
    avg_response_time_ms = models.FloatField(null=True, blank=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.name} - {self.method}"

class EvaluationResult(models.Model):
    run = models.ForeignKey(EvaluationRun, on_delete=models.CASCADE, related_name='results')
    question = models.TextField()
    expected_answer = models.TextField(null=True, blank=True)
    actual_answer = models.TextField()
    retrieved_context = models.TextField()
    
    faithfulness_score = models.FloatField(null=True, blank=True)
    relevancy_score = models.FloatField(null=True, blank=True)
    hallucination_score = models.FloatField(null=True, blank=True)
    context_precision_score = models.FloatField(null=True, blank=True)
    context_recall_score = models.FloatField(null=True, blank=True)
    
    response_time_ms = models.FloatField(null=True, blank=True)
    method_used = models.CharField(max_length=50, null=True, blank=True)

    def __str__(self):
        return f"Result for: {self.question[:50]}"
