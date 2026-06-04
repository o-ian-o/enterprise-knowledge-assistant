from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import EvaluationRun
from .serializers import EvaluationRunSerializer
import threading

class EvaluationRunViewSet(viewsets.ModelViewSet):
    queryset = EvaluationRun.objects.all().order_by('-created_at')
    serializer_class = EvaluationRunSerializer
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['post'])
    def compare(self, request):
        questions = request.data.get('questions', [])
        if not questions:
            return Response({"error": "Provide a list of questions."}, status=400)
            
        from .baseline_comparison import ComparisonRunner
        runner = ComparisonRunner(questions)
        
        # In a real app this would be a Celery task. Here we run in a thread.
        def run_it():
            try:
                runner.run_comparison()
            except Exception as e:
                print(f"Eval Error: {e}")

        t = threading.Thread(target=run_it)
        t.start()
        
        return Response({"status": "Comparison started"}, status=status.HTTP_202_ACCEPTED)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        import numpy as np
        runs = EvaluationRun.objects.filter(status='completed')
        if not runs.exists():
            return Response({})
            
        return Response({
            "avg_faithfulness": np.mean([r.avg_faithfulness for r in runs if r.avg_faithfulness is not None]),
            "avg_relevancy": np.mean([r.avg_relevancy for r in runs if r.avg_relevancy is not None]),
            "avg_hallucination": np.mean([r.avg_hallucination_score for r in runs if r.avg_hallucination_score is not None]),
        })
