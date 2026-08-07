from datetime import timedelta
from django.utils import timezone
from rest_framework import serializers
from .models import Module, Lesson, Video, Notes, MCQ, HTMLEmbed, VideoNote, LessonPost, LessonReply, Assignment, AssignmentSubmission, SubmissionAttempt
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
    embedHtml = serializers.CharField(source='embed_html')

    class Meta:
        model = HTMLEmbed
        fields = ('id', 'title', 'embedHtml', 'order')


class MCQSerializer(serializers.ModelSerializer):
    class Meta:
        model = MCQ
        fields = ('id', 'question', 'options', 'order')


class MCQWithAnswerSerializer(serializers.ModelSerializer):
    correctAnswer = serializers.IntegerField(source='correct_answer')

    class Meta:
        model = MCQ
        fields = ('id', 'question', 'options', 'order', 'correctAnswer', 'explanation')

class LessonSerializer(serializers.ModelSerializer):
    lessonType = serializers.CharField(source='lesson_type')
    estimatedDurationSeconds = serializers.IntegerField(source='estimated_duration_seconds')
    isFreePreview = serializers.BooleanField(source='is_free_preview')
    completed = serializers.SerializerMethodField()
    video = serializers.SerializerMethodField()
    notes = serializers.SerializerMethodField()
    mcqs = serializers.SerializerMethodField()
    embeds = serializers.SerializerMethodField()  
     
    class Meta:
        model = Lesson
        fields = ('id', 'title', 'description', 'order', 'lessonType', 'isFreePreview', 'estimatedDurationSeconds', 'completed', 'video', 'notes', 'mcqs', 'embeds')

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
    assignments = serializers.SerializerMethodField()

    class Meta:
        model = Module
        fields = ('id', 'title', 'description', 'order', 'isPublished', 'durationSeconds', 'batches', 'lessons', 'assignments')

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

    def get_assignments(self, obj):
        is_enrolled = self.context.get('is_enrolled', False)
        # Students only see published assignments
        assignments = obj.assignments.all()
        if not self.context.get('request').user.is_staff:
            assignments = assignments.filter(published_at__lte=timezone.now())
        return [AssignmentSerializer(a, context=self.context).data for a in assignments]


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


class SubmissionAttemptSerializer(serializers.ModelSerializer):
    textAnswer = serializers.CharField(source='text_answer', allow_blank=True, required=False)
    fileUploadUrl = serializers.SerializerMethodField()
    submittedAt = serializers.DateTimeField(source='submitted_at', read_only=True)
    attemptNumber = serializers.IntegerField(source='attempt_number', read_only=True)

    class Meta:
        model = SubmissionAttempt
        fields = ('id', 'attemptNumber', 'textAnswer', 'fileUploadUrl', 'submittedAt')

    def get_fileUploadUrl(self, obj):
        if obj.file_upload:
            return _absolute_url(obj.file_upload.url, self.context)
        return None


class AssignmentSubmissionSerializer(serializers.ModelSerializer):
    studentId = serializers.IntegerField(source='student.id', read_only=True)
    studentName = serializers.SerializerMethodField()
    studentEmail = serializers.CharField(source='student.email', read_only=True)
    obtainedMarks = serializers.DecimalField(source='obtained_marks', max_digits=5, decimal_places=2, required=False, allow_null=True)
    gradedAt = serializers.DateTimeField(source='graded_at', read_only=True)
    gradedById = serializers.IntegerField(source='graded_by_id', read_only=True)
    attempts = SubmissionAttemptSerializer(many=True, read_only=True)
    latestAttempt = SubmissionAttemptSerializer(source='latest_attempt', read_only=True)
    status = serializers.SerializerMethodField()

    class Meta:
        model = AssignmentSubmission
        fields = (
            'id', 'studentId', 'studentName', 'studentEmail', 'obtainedMarks', 
            'feedback', 'gradedAt', 'gradedById', 'status', 'attempts', 'latestAttempt'
        )

    def get_studentName(self, obj):
        return obj.student.get_full_name().strip() or obj.student.username

    def get_status(self, obj):
        if obj.graded_at:
            return 'GRADED'
        if not obj.latest_attempt:
            return 'NOT_SUBMITTED'
        if obj.latest_attempt.submitted_at > obj.assignment.due_date:
            return 'LATE'
        return 'SUBMITTED'


class AssignmentSerializer(serializers.ModelSerializer):
    attachmentUrl = serializers.SerializerMethodField()
    dueDate = serializers.DateTimeField(source='due_date')
    allowLateSubmission = serializers.BooleanField(source='allow_late_submission')
    maxMarks = serializers.DecimalField(source='max_marks', max_digits=5, decimal_places=2)
    createdById = serializers.IntegerField(source='created_by_id', read_only=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)
    publishedAt = serializers.DateTimeField(source='published_at', required=False, allow_null=True)
    
    mySubmission = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    
    class Meta:
        model = Assignment
        fields = (
            'id', 'module', 'title', 'description', 'attachmentUrl', 
            'dueDate', 'allowLateSubmission', 'maxMarks', 'publishedAt',
            'createdById', 'createdAt', 'updatedAt', 'mySubmission', 'status'
        )

    def get_attachmentUrl(self, obj):
        if obj.attachment:
            return _absolute_url(obj.attachment.url, self.context)
        return None

    def get_mySubmission(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return None
        submission = AssignmentSubmission.objects.filter(assignment=obj, student=request.user).first()
        if submission:
            return AssignmentSubmissionSerializer(submission, context=self.context).data
        return None

    def get_status(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return 'NOT_SUBMITTED'
        submission = AssignmentSubmission.objects.filter(assignment=obj, student=request.user).first()
        if submission:
            if submission.graded_at:
                return 'GRADED'
            if submission.latest_attempt and submission.latest_attempt.submitted_at > obj.due_date:
                return 'LATE'
            return 'SUBMITTED'
        return 'NOT_SUBMITTED'

class MentorAssignmentSerializer(AssignmentSerializer):
    statistics = serializers.SerializerMethodField()

    class Meta(AssignmentSerializer.Meta):
        fields = AssignmentSerializer.Meta.fields + ('statistics',)

    def get_statistics(self, obj):
        return getattr(obj, 'precalculated_stats', None)


class MentorAssignmentUpdateSerializer(serializers.ModelSerializer):
    """
    Write-only counterpart to MentorAssignmentSerializer, used solely by
    assignment_detail_view's PATCH. Every field is validated and converted
    by DRF (DateTimeField/BooleanField/DecimalField/FileField) instead of
    being assigned straight from request.data — that's what previously left
    due_date/published_at as raw strings on the in-memory instance, breaking
    the '>' datetime comparison in get_status() on the very same request.
    All fields are optional here since this serializer is only ever
    instantiated with partial=True (partial updates).
    """
    title = serializers.CharField(max_length=300, required=False)
    description = serializers.CharField(required=False, allow_blank=True)
    dueDate = serializers.DateTimeField(source='due_date', required=False)
    publishedAt = serializers.DateTimeField(source='published_at', required=False, allow_null=True)
    maxMarks = serializers.DecimalField(source='max_marks', max_digits=5, decimal_places=2, required=False)
    allowLateSubmission = serializers.BooleanField(source='allow_late_submission', required=False)
    attachment = serializers.FileField(required=False, allow_null=True)

    class Meta:
        model = Assignment
        fields = (
            'title', 'description', 'dueDate', 'publishedAt',
            'maxMarks', 'allowLateSubmission', 'attachment',
        )

