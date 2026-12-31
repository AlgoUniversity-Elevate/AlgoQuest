# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from datetime import timedelta
from rest_framework import serializers
from .models import Module, Lesson, Video, Notes, MCQ, HTMLEmbed, VideoNote, LessonPost, LessonReply, Flashcard, GeneratedQuizQuestion, GeneratedQuizAttempt
from progress.models import LessonProgress


def _absolute_url(url, context):
    """Convert a relative /media/... URL to an absolute URL using the request."""
    if url and url.startswith('/'):
        request = context.get('request')
        if request:
            return request.build_absolute_uri(url)
    return url


class VideoSerializer(serializers.ModelSerializer):
    videoUrl = serializers.SerializerMethodField()
    thumbnailUrl = serializers.URLField(source='thumbnail_url')
    durationSeconds = serializers.IntegerField(source='duration_seconds')
    durationDisplay = serializers.CharField(source='duration_display')
    instructorName = serializers.SerializerMethodField()
    createdAt = serializers.DateTimeField(source='created_at')

    class Meta:
        model = Video
        fields = (
            'id', 'title', 'videoUrl', 'thumbnailUrl',
            'durationSeconds', 'durationDisplay', 'provider',
            'instructorName', 'createdAt',
        )

    def get_videoUrl(self, obj):
        return _absolute_url(obj.effective_video_url, self.context)

    def get_instructorName(self, obj):
        if obj.instructor_id:
            return obj.instructor.name
        return obj.instructor_name_override or ''


class NotesSerializer(serializers.ModelSerializer):
    fileUrl = serializers.SerializerMethodField()
    fileType = serializers.CharField(source='file_type')
    fileSizeBytes = serializers.IntegerField(source='file_size_bytes')
    fileSizeDisplay = serializers.CharField(source='file_size_display')
    allowDownload = serializers.BooleanField(source='allow_download')

    class Meta:
        model = Notes
        fields = ('id', 'title', 'fileUrl', 'fileType', 'fileSizeBytes', 'fileSizeDisplay', 'allowDownload', 'order')

    def get_fileUrl(self, obj):
        return _absolute_url(obj.effective_file_url, self.context)


class HTMLEmbedSerializer(serializers.ModelSerializer):
    embedHtml = serializers.SerializerMethodField()

    class Meta:
        model = HTMLEmbed
        fields = ('id', 'title', 'embedHtml', 'order')

    def get_embedHtml(self, obj):
        from .embed_sanitizer import sanitize_embed_html
        return sanitize_embed_html(obj.embed_html)


class MCQSerializer(serializers.ModelSerializer):
    class Meta:
        model = MCQ
        fields = ('id', 'question', 'options', 'order')


class MCQWithAnswerSerializer(serializers.ModelSerializer):
    correctAnswer = serializers.IntegerField(source='correct_answer')

    class Meta:
        model = MCQ
        fields = ('id', 'question', 'options', 'order', 'correctAnswer', 'explanation')

class FlashcardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Flashcard
        fields = ('id', 'front', 'back', 'order')


class GeneratedQuizQuestionSerializer(serializers.ModelSerializer):
    """
    Serializes quiz questions for initial student retrieval.
    SECURITY DESIGN: Intentionally excludes `correct_answer` and `explanation`
    so students cannot inspect API responses to cheat on the quiz!
    """
    questionType = serializers.CharField(source='question_type')

    class Meta:
        model = GeneratedQuizQuestion
        fields = ('id', 'question', 'questionType', 'options', 'order')


class GeneratedQuizAttemptSerializer(serializers.ModelSerializer):
    """
    Serializes past quiz attempt scores and attempt timestamps for display.
    """
    attemptedAt = serializers.DateTimeField(source='attempted_at')
    totalQuestions = serializers.IntegerField(source='total_questions')

    class Meta:
        model = GeneratedQuizAttempt
        fields = ('id', 'score', 'totalQuestions', 'attemptedAt')


class LessonSerializer(serializers.ModelSerializer):
    lessonType = serializers.CharField(source='lesson_type')
    estimatedDurationSeconds = serializers.IntegerField(source='estimated_duration_seconds')
    isFreePreview = serializers.BooleanField(source='is_free_preview')
    completed = serializers.SerializerMethodField()
    video = serializers.SerializerMethodField()
    notes = serializers.SerializerMethodField()
    mcqs = serializers.SerializerMethodField()
    embeds = serializers.SerializerMethodField()  
    flashcards = serializers.SerializerMethodField()
    generatedQuiz = serializers.SerializerMethodField()
    quizAttempt = serializers.SerializerMethodField()
     
    class Meta:
        model = Lesson
        fields = ('id', 'title', 'description', 'order', 'lessonType', 'isFreePreview', 'estimatedDurationSeconds', 'completed', 'video', 'notes', 'mcqs', 'embeds', 'flashcards', 'generatedQuiz', 'quizAttempt')

    def get_video(self, obj):
        if hasattr(obj, 'video'):
            return VideoSerializer(obj.video, context=self.context).data
        return None

    def get_notes(self, obj):
        return NotesSerializer(obj.notes.all(), many=True, context=self.context).data

    def get_mcqs(self, obj):
        return MCQWithAnswerSerializer(obj.mcqs.all(), many=True, context=self.context).data

    def get_embeds(self, obj):
        return HTMLEmbedSerializer(obj.embeds.all(), many=True, context=self.context).data
    
    def get_flashcards(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return []
        flashcards = obj.flashcards.filter(user=request.user)
        return FlashcardSerializer(flashcards, many=True, context=self.context).data

    def get_generatedQuiz(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return []
        questions = obj.generated_quiz_questions.filter(user=request.user)
        return GeneratedQuizQuestionSerializer(questions, many=True, context=self.context).data

    def get_quizAttempt(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None
        attempt = obj.generated_quiz_attempts.filter(user=request.user).first()
        if not attempt:
            return None
        return GeneratedQuizAttemptSerializer(attempt).data
    def get_completed(self, obj):
        request = self.context.get("request")

        if not request or not request.user.is_authenticated:
            return False

        progress = LessonProgress.objects.filter(
            user=request.user,
            lesson=obj
        ).first()

        return progress.completed if progress else False


class LockedLessonSerializer(serializers.ModelSerializer):
    lessonType = serializers.CharField(source='lesson_type')
    estimatedDurationSeconds = serializers.IntegerField(source='estimated_duration_seconds')
    isFreePreview = serializers.BooleanField(source='is_free_preview')

    class Meta:
        model = Lesson
        fields = ('id', 'title', 'order', 'lessonType', 'isFreePreview', 'estimatedDurationSeconds')


class LessonAdminSerializer(LessonSerializer):
    def get_mcqs(self, obj):
        return MCQWithAnswerSerializer(obj.mcqs.all(), many=True, context=self.context).data


class ModuleSerializer(serializers.ModelSerializer):
    isPublished = serializers.BooleanField(source='is_published')
    durationSeconds = serializers.SerializerMethodField()
    batches = serializers.SerializerMethodField()
    lessons = serializers.SerializerMethodField()

    class Meta:
        model = Module
        fields = ('id', 'title', 'description', 'order', 'isPublished', 'durationSeconds', 'batches', 'lessons')

    def get_durationSeconds(self, obj):
        return sum(l.estimated_duration_seconds for l in obj.lessons.all() if l.is_published)

    def get_batches(self, obj):
        return [{'id': b.id, 'name': b.name} for b in obj.batches.all()]

    def get_lessons(self, obj):
        is_enrolled = self.context.get('is_enrolled', False)
        published_lessons = obj.lessons.filter(is_published=True)
        result = []
        for lesson in published_lessons:
            if is_enrolled or lesson.is_free_preview:
                result.append(LessonSerializer(lesson, context=self.context).data)
            else:
                result.append(LockedLessonSerializer(lesson, context=self.context).data)
        return result


class VideoNoteSerializer(serializers.ModelSerializer):
    lessonId = serializers.IntegerField(source='lesson_id', read_only=True)
    lessonTitle = serializers.CharField(source='lesson.title', read_only=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)

    class Meta:
        model = VideoNote
        fields = ('id', 'lessonId', 'lessonTitle', 'content', 'timestamp', 'createdAt')
        read_only_fields = ('id', 'lessonId', 'lessonTitle', 'createdAt')


def _user_initials(user):
    name = user.get_full_name().strip() or user.username
    parts = name.split()
    if len(parts) >= 2:
        return (parts[0][0] + parts[-1][0]).upper()
    return name[:2].upper()


class LessonReplySerializer(serializers.ModelSerializer):
    authorName = serializers.SerializerMethodField()
    authorInitials = serializers.SerializerMethodField()
    isOwn = serializers.SerializerMethodField()
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)
    isEdited = serializers.SerializerMethodField()
    editCount = serializers.IntegerField(source='edit_count', read_only=True)

    class Meta:
        model = LessonReply
        fields = ('id', 'content', 'authorName', 'authorInitials', 'isOwn', 'createdAt', 'updatedAt', 'isEdited', 'editCount')

    def get_authorName(self, obj):
        return obj.user.get_full_name().strip() or obj.user.username

    def get_authorInitials(self, obj):
        return _user_initials(obj.user)

    def get_isOwn(self, obj):
        request = self.context.get('request')
        return bool(request and request.user.is_authenticated and obj.user_id == request.user.pk)

    def get_isEdited(self, obj):
        return (obj.updated_at - obj.created_at) > timedelta(seconds=5)


class LessonPostSerializer(serializers.ModelSerializer):
    authorName = serializers.SerializerMethodField()
    authorInitials = serializers.SerializerMethodField()
    isOwn = serializers.SerializerMethodField()
    isPinned = serializers.BooleanField(source='is_pinned', read_only=True)
    upvoteCount = serializers.SerializerMethodField()
    hasUpvoted = serializers.SerializerMethodField()
    replyCount = serializers.SerializerMethodField()
    replies = LessonReplySerializer(many=True, read_only=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)
    isEdited = serializers.SerializerMethodField()
    editCount = serializers.IntegerField(source='edit_count', read_only=True)

    class Meta:
        model = LessonPost
        fields = (
            'id', 'content', 'authorName', 'authorInitials', 'isOwn',
            'isPinned', 'upvoteCount', 'hasUpvoted', 'replyCount', 'replies',
            'createdAt', 'updatedAt', 'isEdited', 'editCount',
        )

    def get_authorName(self, obj):
        return obj.user.get_full_name().strip() or obj.user.username

    def get_authorInitials(self, obj):
        return _user_initials(obj.user)

    def get_isOwn(self, obj):
        request = self.context.get('request')
        return bool(request and request.user.is_authenticated and obj.user_id == request.user.pk)

    def get_upvoteCount(self, obj):
        return obj.upvoted_by.count()

    def get_hasUpvoted(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.upvoted_by.filter(pk=request.user.pk).exists()
        return False

    def get_replyCount(self, obj):
        return obj.replies.count()

    def get_isEdited(self, obj):
        return (obj.updated_at - obj.created_at) > timedelta(seconds=5)


class ModuleAdminSerializer(serializers.ModelSerializer):
    isPublished = serializers.BooleanField(source='is_published')
    batches = serializers.SerializerMethodField()
    lessons = serializers.SerializerMethodField()

    class Meta:
        model = Module
        fields = ('id', 'title', 'description', 'order', 'isPublished', 'batches', 'lessons')

    def get_batches(self, obj):
        return [{'id': b.id, 'name': b.name} for b in obj.batches.all()]

    def get_lessons(self, obj):
        return [LessonAdminSerializer(lesson, context=self.context).data for lesson in obj.lessons.all()]
