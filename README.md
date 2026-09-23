# Aprendizagem-Profunda
Esse repositório será utilizado para desenvolvimento do trabalho final da disciplina de Aprendizagem Profunda

## Extração dos dados
Podem ser ou baixados acessando a página https://cseweb.ucsd.edu/~jmcauley/datasets.html?fbclid=IwAR0AAvqd2YGYyOsFc9NyQiH59nGsyBoqyDf8QhMJPP5J8cOdbIuLjDuMLYg#amazon_reviews ou utilizando a biblioteca Hugginface datasets (Precisa ser versão menos que a 4.0, o requeriments do pojeto já está na 3.6 que é suficiente), usando o seguinte código: 

´´´
import datasets
datasets.logging.set_verbosity_error()
dataset = load_dataset("McAuley-Lab/Amazon-Reviews-2023", "raw_review_All_Beauty", trust_remote_code=True)
´´´

## Tratamento dos dados
Analisando a saída dos dados em um primeiro momento, identifiquei a necessidade de tratamento dos dados para por explorar eles melhor, as tabelas abaixo por tabela mostram o que cada uma precisa que seja adequado.
