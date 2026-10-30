#!/usr/bin/env bash
# Valida el título del PR con commitlint. Si no cumple, lo reemplaza por el header de un commit
# del PR (prioridad: breaking > feat > fix > perf > el resto) y valida el nuevo.
# Entorno: PR_TITLE, PR_NUMBER, GH_TOKEN, GH_REPO.
set -euo pipefail

cumple() { printf '%s\n' "$1" | yarn --silent commitlint >/dev/null 2>&1; }

if cumple "$PR_TITLE"; then
  echo "Título válido: $PR_TITLE"
  exit 0
fi

# commitlint deja pasar merges y reverts automáticos: se exige tipo explícito.
convencional='^[a-z]+(\([^)]*\))?!?: .+'

breaking="" feat="" fix="" perf="" otro=""
while IFS= read -r header; do
  [[ $header =~ $convencional ]] && cumple "$header" || continue
  tipo=${header%%:*}
  if [[ $tipo == *! ]]; then        : "${breaking:=$header}"
  elif [[ $tipo == feat* ]]; then   : "${feat:=$header}"
  elif [[ $tipo == fix* ]]; then    : "${fix:=$header}"
  elif [[ $tipo == perf* ]]; then   : "${perf:=$header}"
  else                              : "${otro:=$header}"
  fi
done < <(gh api --paginate "repos/$GH_REPO/pulls/$PR_NUMBER/commits" --jq '.[].commit.message | split("\n")[0]')

nuevo=${breaking:-${feat:-${fix:-${perf:-$otro}}}}
if [[ -z $nuevo ]]; then
  echo "::error::El título \"$PR_TITLE\" no sigue Conventional Commits y ningún commit del PR sirve para reemplazarlo. Renómbralo como 'tipo: descripción' (ej. 'fix: corrige el login')."
  exit 1
fi

gh pr edit "$PR_NUMBER" --title "$nuevo"
gh pr comment "$PR_NUMBER" --body "El título \`$PR_TITLE\` no seguía Conventional Commits; se reemplazó por \`$nuevo\` (tomado de los commits). Puedes editarlo: se volverá a validar."
echo "Título reemplazado: $PR_TITLE -> $nuevo"

# La edición hecha con GITHUB_TOKEN no dispara otro run: se valida aquí.
cumple "$nuevo"
