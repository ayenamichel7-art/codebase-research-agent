from rest_framework import serializers
from .models import Repository, ResearchSession, AgentFinding

class RepositorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Repository
        fields = '__all__'

class AgentFindingSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentFinding
        fields = '__all__'

class ResearchSessionSerializer(serializers.ModelSerializer):
    findings = AgentFindingSerializer(many=True, read_only=True)
    repository_url = serializers.URLField(write_only=True)
    
    class Meta:
        model = ResearchSession
        fields = ['id', 'repository', 'repository_url', 'question', 'answer', 'status', 'total_tokens', 'created_at', 'findings']
        read_only_fields = ['repository', 'answer', 'status', 'total_tokens', 'created_at', 'findings']

    def create(self, validated_data):
        repo_url = validated_data.pop('repository_url')
        repo_name = repo_url.split('/')[-1].replace('.git', '')
        
        repository, _ = Repository.objects.get_or_create(
            url=repo_url,
            defaults={'name': repo_name}
        )
        
        session = ResearchSession.objects.create(
            repository=repository,
            **validated_data
        )
        return session
