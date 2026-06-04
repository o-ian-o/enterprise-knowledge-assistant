from rest_framework import serializers
from .models import EvaluationRun, EvaluationResult

class EvaluationResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = EvaluationResult
        fields = '__all__'

class EvaluationRunSerializer(serializers.ModelSerializer):
    results = EvaluationResultSerializer(many=True, read_only=True)
    
    class Meta:
        model = EvaluationRun
        fields = '__all__'
