package br.com.magnoolivee.deliveryops;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
@SpringBootTest @AutoConfigureMockMvc
class DemandControllerTest {
  @Autowired MockMvc mvc;
  @Test void criaListaEAvancaDemanda() throws Exception {
    mvc.perform(post("/api/demands").contentType(MediaType.APPLICATION_JSON)
        .content("{\"title\":\"Nova demanda\",\"type\":\"TAREFA\",\"priority\":\"ALTA\",\"assignee\":\"Magno\",\"blocked\":false}"))
      .andExpect(status().isCreated()).andExpect(jsonPath("$.status").value("BACKLOG"))
      .andExpect(jsonPath("$.risk.score").value(25));
    mvc.perform(get("/api/dashboard")).andExpect(status().isOk()).andExpect(jsonPath("$.total").isNumber());
    mvc.perform(get("/api/demands")).andExpect(status().isOk()).andExpect(jsonPath("$[0].title").exists());
  }
}
