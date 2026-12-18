{{- define "netpol-web.name" -}}
{{- .Chart.Name -}}
{{- end -}}

{{- define "netpol-web.fullname" -}}
{{- if contains .Chart.Name .Release.Name -}}
{{- .Release.Name | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- printf "%s-%s" .Release.Name .Chart.Name | trunc 63 | trimSuffix "-" -}}
{{- end -}}
{{- end -}}

{{- define "netpol-web.labels" -}}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version }}
app.kubernetes.io/name: {{ include "netpol-web.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
app.kubernetes.io/component: web
app.kubernetes.io/part-of: netpol-web
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end -}}

{{- define "netpol-web.selectorLabels" -}}
app.kubernetes.io/name: {{ include "netpol-web.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}
