package com.taskease.collegeapp.Model.Response

data class LectureSlot(val subject: String?, val startTime: String?, val endTime: String?, val room: String?)
data class AttendanceRisk(val subject: String?, val percentage: Double?, val lecturesNeededFor75: Int?)
data class DueAssignment(val title: String?, val dueDate: String?)
data class UxHomeContent(
    val greeting: String?, val date: String?, val role: String?,
    val todayLectures: List<LectureSlot>?, val nextLecture: LectureSlot?,
    val attendanceOverall: Double?, val attendanceRisk: List<AttendanceRisk>?,
    val assignmentsDue: List<DueAssignment>?, val storesOpen: Map<String, Boolean>?,
    val insights: List<String>?, val agentSuggestions: List<String>?
)
data class UxHomeResponseModel(val CONTENT: UxHomeContent?, val MSG: String?, val STS: String?)
data class AgentAnswerContent(val intent: String?, val answer: String?, val grounded: Boolean?)
data class AgentQueryResponseModel(val CONTENT: AgentAnswerContent?, val MSG: String?, val STS: String?)
