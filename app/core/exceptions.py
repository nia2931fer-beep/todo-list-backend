"""Exceção de domínio (ou de negócio) da aplicação
"""
class ErroDeDominio(Exception):
    """Classe base de todo erro previsto de negócio.
    
    A mensagem padrão fica na classe para que quem lança a exeção não precise
    repeti-la em cada `raise`, mas possa sobrescrevê-la quando houver um 
    detalhe útil a acrescentar.
    """
    mensagem = "Não foi possível conclir a operação."

    def __init__(self, mensagem: str | None = None) -> None:
        self.mensagem = mensagem or type(self).mensagem
        super().__init__(self.mensagem)

#==================================================================================
# Recursos inexistente - acamada HTTP traduz esta família em 404
#==================================================================================

class RecursoNaoEncontrado(ErroDeDominio):
    """Pedir um registro que não existe."""

    mensagem = "Recurso não encontrado."

class UsuarioNaoEncontrado(RecursoNaoEncontrado):
    mensagem = "Usuário não encontrado."

class TarefaNaoEncontrada(RecursoNaoEncontrado):
    mensagem = "Tarefa não encontrada."

#===================================================================================
# Regra de negócio violada - a camada HTTP traduz esta família em 422
#===================================================================================
class RegraDeNegocioViolada(ErroDeDominio):
    """A operação é compreensível , mas contraria uma regra de negócio."""

    mensagem = "Operação recusada por uma regra de negócio"

class TituloObrigatorio(RegraDeNegocioViolada):
    mensagem = "O título da tarrefa não pode ficar vazio."

class ValorInvalido(RegraDeNegocioViolada):
    """Valor fora do conjunto aceito por um campo do domínio."""

    mensagem = "Valor inválido para o campo."


#===================================================================================
# Conflito e autenticação - a camada HTTP traduz em 409 e 401
#===================================================================================

class EmailJaCadastrado(ErroDeDominio):
    """RN-01: um e-mail não pode ser usado por dois usuários.
    A mensagem é a mesma que o front-end já exive hoje no cadastro.
    """
    mensagem = "Já existe uma conta com este e-mail."

class NaoAutenticado(ErroDeDominio):
    """Família dos erros de identidade - a camada HTTP traduz em 401."""
    mensagem = "É preciso entrar na conta para continuar."

class CredenciaisInvalidas(NaoAutenticado):
    """E-mail inexistente ou senha incorreta."""
    mensagem = "E-mail ou senha incorretos." #401

class TokenInvalido(NaoAutenticado):
    """Tokens de acesso ausente, expirado, adulterado ou de usuário removido."""
    mensagem = "Sessão inválida. Entre novamente."

class AcessoNaoEncontrado(ErroDeDominio):
    """Tentaiva de mexer em uma tarefa que pertence a outro usuário."""
    mensagem = "Esta tarefa pertence a outro usuário."
    

# --------------------------------------------------------------------------
# Recuperação de senha e serviços externos
# --------------------------------------------------------------------------

class TokenDeRedefinicaoInvalido(RegraDeNegocioViolada):
    """Link de redefinição inexistente, vencido ou já usado (422).

    A mensagem é a mesma nos três casos: a pessoa só precisa saber que tem de
   pedir um link novo.
    """

    mensagem = "Link inválido ou expirado. Peça um novo e-mail de redefinição."


class FalhaNoEnvioDeEmail(ErroDeDominio):
    """O serviço de e-mail recusou o envio ou não respondeu (503)."""

    mensagem = "Não foi possível enviar o e-mail agora. Tente novamente em alguns minutos."