package com.taskease.collegeapp.Model.Request

data class ErpRecordRequestModel(val title: String, val status: String? = null,
                                 val ownerId: Int? = null, val data: Map<String, Any> = emptyMap())
