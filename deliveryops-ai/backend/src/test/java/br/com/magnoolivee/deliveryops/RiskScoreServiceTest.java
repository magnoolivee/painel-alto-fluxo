package br.com.magnoolivee.deliveryops;
import br.com.magnoolivee.deliveryops.domain.Demand;
import br.com.magnoolivee.deliveryops.service.RiskScoreService;
import org.junit.jupiter.api.Test;
import static br.com.magnoolivee.deliveryops.domain.Enums.*;
import static org.junit.jupiter.api.Assertions.*;
class RiskScoreServiceTest {
  @Test void incidenteCriticoBloqueadoTemRiscoAltoComMotivos(){
    Demand d = new Demand("x", null, DemandType.INCIDENTE, DemandStatus.FAZENDO, Priority.CRITICA, "Magno", null, true, null, "TEST", null);
    var risk = new RiskScoreService().evaluate(d, 5);
    assertEquals(90, risk.score()); assertEquals("ALTO", risk.level()); assertFalse(risk.reasons().isEmpty());
  }
  @Test void concluidaTemScoreZero(){
    Demand d = new Demand("x", null, DemandType.TAREFA, DemandStatus.CONCLUIDO, Priority.CRITICA, "Magno", null, true, null, "TEST", null);
    assertEquals(0, new RiskScoreService().evaluate(d, 9).score());
  }
}
