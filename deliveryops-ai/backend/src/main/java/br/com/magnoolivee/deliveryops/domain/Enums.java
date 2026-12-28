package br.com.magnoolivee.deliveryops.domain;
public final class Enums {
  private Enums() {}
  public enum DemandType { HISTORIA, TAREFA, INCIDENTE, MELHORIA }
  public enum DemandStatus { BACKLOG, A_FAZER, FAZENDO, REVISAO, CONCLUIDO }
  public enum Priority { BAIXA, MEDIA, ALTA, CRITICA }
}
