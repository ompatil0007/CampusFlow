package com.taskease.collegeapp.Model.Response

data class ErpField(val name: String?, val label: String?, val type: String?,
                    val required: Boolean?, val options: List<String>?)
data class ErpModule(val key: String?, val title: String?, val icon: String?,
                     val description: String?, val fields: List<ErpField>?,
                     val statuses: List<String>?, val studentCreate: Boolean?)
data class ErpModulesResponseModel(val CONTENT: List<ErpModule>?, val MSG: String?, val STS: String?)
data class ErpRecord(val id: Int?, val module: String?, val ownerId: Int?, val title: String?,
                     val status: String?, val data: Map<String, Any>?)
data class ErpRecordPage(val items: List<ErpRecord>?, val total: Int?, val page: Int?, val pageSize: Int?)
data class ErpRecordsResponseModel(val CONTENT: ErpRecordPage?, val MSG: String?, val STS: String?)
data class ErpCreateResponseModel(val CONTENT: ErpRecord?, val MSG: String?, val STS: String?)
