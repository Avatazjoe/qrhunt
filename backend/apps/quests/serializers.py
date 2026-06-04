from rest_framework import serializers
from .models import Quest, QuestProgress

class QuestSerializer(serializers.ModelSerializer):
    user_progress = serializers.SerializerMethodField()
    class Meta:
        model = Quest
        fields = ("id","title","description","quest_type","conditions","reward_xp",
                  "reward_badge_key","is_active","active_from","active_until",
                  "faction_restriction","user_progress")
    def get_user_progress(self, obj):
        req = self.context.get("request")
        if not req or not req.user.is_authenticated: return None
        try:
            p = QuestProgress.objects.get(user=req.user, quest=obj)
            return {"is_complete": p.is_complete, "progress_pct": p.progress_pct, "current": p.current_count}
        except QuestProgress.DoesNotExist:
            return {"is_complete": False, "progress_pct": 0, "current": 0}
